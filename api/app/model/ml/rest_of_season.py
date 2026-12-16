"""Rest-of-season value from the ML model (P4 step 13a, ADR-077): the weekly model carried across
the remaining schedule, as `model.rest_of_season` does with 1.0.0.

Every remaining week is projected with only what is known **now** (the first remaining week):
games, scores and depth charts from before it; that week's opponent, home or away, roof and
rest from the schedule; betting lines only where posted for the first week, estimated from the
teams' scoring for later ones (ADR-085). Facts that would drift only because time passes are
held at their first-week value: his depth tier, weeks since his last game and back from a
reserve list. Injuries last as `model.rest_of_season._injury_for` says. Byes give 0.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.model.ml.data import ModelData
from app.model.ml.features import TARGET_COLUMNS, build_features
from app.model.ml.project import project
from app.model.ml.team import TEAM_POSITIONS, project_team
from app.model.ml.team_features import build_team_features
from app.model.ml.train import ModelSet
from app.model.rest_of_season import Horizon, _injury_for

HELD = ("depth_tier", "weeks_since_last_game", "back_from_reserve")


def known_at(data: ModelData, season: int, week: int) -> ModelData:
    """`data` as of the start of (season, week): later games keep their schedule but lose their
    scores, and every game after `week` its betting line; stats, injury reports and depth charts
    after it are dropped."""

    def before(f: pd.DataFrame) -> pd.Series:
        return (f["season"] < season) | ((f["season"] == season) & (f["week"] < week))

    def upto(f: pd.DataFrame) -> pd.Series:
        return (f["season"] < season) | ((f["season"] == season) & (f["week"] <= week))

    games = data.games.copy()
    later = ~before(games)
    games.loc[later, ["home_score", "away_score"]] = np.nan
    games.loc[~upto(games), ["spread_line", "total_line"]] = np.nan
    return ModelData(
        stats=data.stats[before(data.stats)],
        games=games,
        injuries=data.injuries[upto(data.injuries)],
        depth=data.depth[upto(data.depth)],
        background=data.background,
    )


def _depth_carried(data: ModelData, season: int, weeks: tuple[int, ...]) -> ModelData:
    """Each player's newest depth tier copied into every remaining week."""
    d = data.depth
    if d.empty:
        return data
    latest = d.sort_values(["season", "week"]).groupby("gsis_id").tail(1)
    copies = [latest.assign(season=season, week=w) for w in weeks]
    depth = pd.concat([d, *copies], ignore_index=True).drop_duplicates(
        ["gsis_id", "season", "week"], keep="last"
    )
    return ModelData(data.stats, data.games, data.injuries, depth, data.background)


def ml_rest_of_season(
    models: ModelSet,
    data: ModelData,
    targets: pd.DataFrame,
    season: int,
    horizon: Horizon,
    schedule: dict[int, dict[str, str]],
    rules: dict[str, float],
) -> pd.DataFrame:
    """`project_rest_of_season`'s output (targets + `ros_points`, `games`, `weekly`) from the ML
    model. `targets`: gsis_id, position, team, optional injury_status and depth_chart_order;
    `data` may run past the first remaining week: `known_at` cuts it."""
    out = targets.reset_index(drop=True).copy()
    if out.empty or not horizon.weeks:
        out["ros_points"] = 0.0
        out["games"] = 0
        out["weekly"] = pd.Series([[] for _ in range(len(out))], index=out.index, dtype=object)
        return out
    first = horizon.weeks[0]
    now = _depth_carried(known_at(data, season, first), season, horizon.weeks)
    rows = []
    for i, week in enumerate(horizon.weeks):
        games = schedule.get(week) or {}
        for r, t in enumerate(out.to_dict("records")):
            opponent = games.get(str(t.get("team") or ""))
            rows.append({"row": r, "i": i, "week": week, "opponent": opponent,
                         "gsis_id": t["gsis_id"], "season": season, "position": t["position"],
                         "team": t.get("team"),
                         "injury_status": _injury_for(t.get("injury_status"), i,
                                                      t.get("missed_weeks", 0)),
                         "depth_chart_order": t.get("depth_chart_order")})  # fmt: skip
    long = pd.DataFrame(rows)
    playing = long[long["opponent"].notna() & long["gsis_id"].notna()].reset_index(drop=True)
    points = pd.Series(0.0, index=long.index)
    if not playing.empty:
        pts = _project(models, now, playing, rules)
        key = list(zip(playing["row"], playing["week"], strict=True))
        lookup = dict(zip(key, pts, strict=True))
        points = pd.Series([lookup.get((r, w), 0.0) for r, w in zip(long["row"], long["week"],
                                                                     strict=True)])  # fmt: skip
    long["points"] = points.to_numpy()
    long["weight"] = long["week"].map(horizon.weights)
    totals = (long["points"] * long["weight"]).groupby(long["row"]).sum()
    out["ros_points"] = totals.reindex(range(len(out)), fill_value=0.0).round(2).to_numpy()
    played = long[long["opponent"].notna()].groupby("row").size()
    out["games"] = played.reindex(range(len(out)), fill_value=0).astype(int).to_numpy()
    weekly: list[list[dict[str, Any]]] = [[] for _ in range(len(out))]
    for rec in long.to_dict("records"):
        weekly[int(rec["row"])].append(
            {"week": int(rec["week"]), "points": round(float(rec["points"]), 2),
             "weight": float(rec["weight"]),
             "opponent": None if pd.isna(rec["opponent"]) else str(rec["opponent"])}
        )  # fmt: skip
    out["weekly"] = pd.Series(weekly, index=out.index, dtype=object)
    return out


def _project(
    models: ModelSet, data: ModelData, rows: pd.DataFrame, rules: dict[str, float]
) -> np.ndarray:
    """Points as if he plays, times the injury multiplier, for every (player, week) row."""
    out = np.zeros(len(rows))
    team = rows["position"].isin(TEAM_POSITIONS).to_numpy()
    live = rows[["injury_status", "depth_chart_order"]].reset_index(drop=True)
    if (~team).any():
        skill = rows[~team].reset_index(drop=True)
        f = build_features(data, skill[list(TARGET_COLUMNS)])
        f = _hold(f, skill)
        f = pd.concat([f.reset_index(drop=True), live[~team].reset_index(drop=True)], axis=1)
        out[~team] = project(models, f, rules)["points"].to_numpy()
    if team.any() and any(p in TEAM_POSITIONS for p, _ in models.models):
        kd = rows[team].reset_index(drop=True)
        f = build_team_features(data, kd[list(TARGET_COLUMNS)])
        f = f.assign(injury_status=kd["injury_status"].to_numpy())
        out[team] = project_team(models, f, rules)["points"].to_numpy()
    return out


def _hold(features: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """HELD inputs at each player's first-remaining-week value (time passing is not news)."""
    f = features.reset_index(drop=True).copy()
    first = rows["i"].to_numpy() == rows.groupby("gsis_id")["i"].transform("min").to_numpy()
    for col in HELD:
        if col in f.columns:
            at_first = pd.Series(f[col].to_numpy()[first], index=rows["gsis_id"].to_numpy()[first])
            at_first = at_first[~at_first.index.duplicated()]
            f[col] = rows["gsis_id"].map(at_first).to_numpy()
    return f
