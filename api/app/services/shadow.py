"""The ML model's rows, computed beside 1.0.0 (P4 step 10c, ADR-081; shipped as 2.0.0 in step
11, ADR-087): projected for exactly the same players, weeks and scoring, stored as its own
`model_version` rows, frozen at kickoff and graded.

Every position comes from the live training (`model_trainings`, ADR-073/076), ranged by the
league's scoring family (ADR-079): QB, RB, WR and TE since 2.0.0, kickers and defenses since
2.1.0 (ADR-088). Nothing here may disturb 1.0.0: the caller runs it in a savepoint.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, Player
from app.logging import get_logger
from app.model.distribution import apply_range, load_ranges
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.explain import USUAL_GAMES, explain
from app.model.ml.features import SKILL, TARGET_COLUMNS, build_features
from app.model.ml.project import project
from app.model.ml.team import TEAM_POSITIONS, project_team
from app.model.ml.team_features import build_team_features
from app.model.ml.train import METHOD_VERSION, ModelSet
from app.services.late_injuries import effective_status
from app.services.trainings import live_training, models_of

log = get_logger("shadow")


def ml_rows(
    models: ModelSet,
    features: pd.DataFrame,
    targets: pd.DataFrame,
    rules: dict[str, float],
    history: pd.DataFrame | None = None,
    owner: np.ndarray | None = None,
) -> list[dict[str, Any]]:
    """2.0.0 rows for skill players with a game: points as if he plays (ADR-068), the range for
    the league's scoring family, the chance he plays and the chance-weighted value; with
    `history` (his last games' feature rows, `owner` = which row each belongs to), the
    explanation against his usual (ADR-080, ADR-084)."""
    if targets.empty:
        return []
    out = project(models, features, rules)
    factors: list[list[dict[str, Any]]] = [[] for _ in range(len(targets))]
    if history is not None and owner is not None:
        try:  # the reasons are extra: a failure here must not cost the projections
            factors = explain(models, features, history, owner, rules)
        except Exception:
            log.exception("explanations_failed", rows=len(targets))
    ranges = load_ranges(METHOD_VERSION).for_rules(rules)
    rows = []
    for t, (_, r), why in zip(targets.to_dict("records"), out.iterrows(), factors, strict=True):
        p10, p50, p90 = apply_range(float(r["points"]), str(t["position"]), ranges)
        rows.append({"player_id": int(t["player_id"]), "points": float(r["points"]),
                     "p10": p10, "p50": p50, "p90": p90, "factors": why,
                     "p_play": float(r["p_play"]), "expected": float(r["expected"])})  # fmt: skip
    return rows


def team_rows(
    models: ModelSet,
    features: pd.DataFrame,
    targets: pd.DataFrame,
    rules: dict[str, float],
    history: pd.DataFrame | None = None,
    owner: np.ndarray | None = None,
) -> list[dict[str, Any]]:
    """Kicker and defense rows (ADR-088): points, the range for the league's scoring family, the
    chance he plays (0 for a kicker ruled out, else 1) and, with `history`, the explanation
    against the last games (as `ml_rows`)."""
    if targets.empty:
        return []
    out = project_team(models, features, rules)
    factors: list[list[dict[str, Any]]] = [[] for _ in range(len(targets))]
    if history is not None and owner is not None:
        try:  # the reasons are extra: a failure here must not cost the projections
            factors = explain(models, features, history, owner, rules, team=True)
        except Exception:
            log.exception("team_explanations_failed", rows=len(targets))
    ranges = load_ranges(METHOD_VERSION).for_rules(rules)
    rows = []
    records = zip(targets.to_dict("records"), out.to_dict("records"), factors, strict=True)
    for t, r, why in records:
        p10, p50, p90 = apply_range(float(r["points"]), str(t["position"]), ranges)
        rows.append({"player_id": int(t["player_id"]), "points": float(r["points"]),
                     "p10": p10, "p50": p50, "p90": p90, "factors": why,
                     "p_play": float(r["p_play"]), "expected": float(r["expected"])})  # fmt: skip
    return rows


def recent_games(
    data: ModelData, targets: pd.DataFrame, season: int, week: int
) -> tuple[pd.DataFrame, np.ndarray]:
    """His last USUAL_GAMES games before this week (reaching into last season), as
    build_features targets at his position today, and which `targets` row each belongs to."""
    stats = data.stats
    if stats.empty:
        return pd.DataFrame(columns=list(TARGET_COLUMNS)), np.zeros(0, dtype=int)
    row_of = {g: i for i, g in enumerate(targets["gsis_id"])}
    position = dict(zip(targets["gsis_id"], targets["position"], strict=True))
    before = (stats["season"] < season) | ((stats["season"] == season) & (stats["week"] < week))
    games = stats[stats["gsis_id"].isin(row_of.keys()) & before]
    games = games.sort_values(["season", "week"]).groupby("gsis_id").tail(USUAL_GAMES)
    past = (
        games[["gsis_id", "season", "week", "team", "opponent"]]
        .assign(position=games["gsis_id"].map(position))[list(TARGET_COLUMNS)]
        .reset_index(drop=True)
    )
    return past, past["gsis_id"].map(row_of).to_numpy(dtype=int)


async def shadow_rows(
    db: AsyncSession,
    league: League,
    season: int,
    week: int,
    players: list[Player],
    opponents: dict[str, str],
    v1_result: pd.DataFrame,
) -> tuple[list[dict[str, Any]], int | None]:
    """The 2.0.0 rows for `players` (those 1.0.0 just projected), and the training used; no
    rows when no training is live yet."""
    live = await live_training(db)
    if live is None:
        log.info("shadow_skipped_no_live_training", league_id=league.id, week=week)
        return [], None
    modelled = [p for p in players if p.position in (*SKILL, *TEAM_POSITIONS) and p.gsis_id]
    playing = [p for p in modelled if (p.nfl_team or "") in opponents]
    bye = [p for p in modelled if (p.nfl_team or "") not in opponents]
    every = pd.DataFrame(
        [{"player_id": p.id, "gsis_id": p.gsis_id, "season": season, "week": week,
          "position": p.position, "team": p.nfl_team, "opponent": opponents[p.nfl_team or ""],
          "injury_status": effective_status(p, season, week),
          "depth_chart_order": p.depth_chart_order}
         for p in playing]
    )  # fmt: skip
    rows: list[dict[str, Any]] = []
    team = every["position"].isin(TEAM_POSITIONS) if not every.empty else pd.Series(dtype=bool)
    targets = every[~team].reset_index(drop=True) if not every.empty else every
    kickers_defenses = every[team].reset_index(drop=True) if not every.empty else every
    data = await load_model_data(db, [season - 1, season]) if not every.empty else None
    if not kickers_defenses.empty and data is not None:
        past, owner = recent_games(data, kickers_defenses, season, week)
        both = build_team_features(data, pd.concat([kickers_defenses[list(TARGET_COLUMNS)], past],
                                                   ignore_index=True))  # fmt: skip
        n = len(kickers_defenses)
        features = both.iloc[:n].assign(injury_status=kickers_defenses["injury_status"].to_numpy())
        rows += team_rows(models_of(live), features, kickers_defenses, league.scoring_rules,
                          both.iloc[n:].reset_index(drop=True), owner)  # fmt: skip
    if not targets.empty and data is not None:
        past, owner = recent_games(data, targets, season, week)
        both = build_features(data, pd.concat([targets[list(TARGET_COLUMNS)], past],
                                              ignore_index=True))  # fmt: skip
        features, history = both.iloc[: len(targets)], both.iloc[len(targets) :]
        live_status = targets[["injury_status", "depth_chart_order"]].reset_index(drop=True)
        features = pd.concat([features.reset_index(drop=True), live_status], axis=1)
        rows += ml_rows(models_of(live), features, targets, league.scoring_rules,
                        history.reset_index(drop=True), owner)  # fmt: skip
    rows += [{"player_id": p.id, "points": 0.0, "p10": 0.0, "p50": 0.0, "p90": 0.0,
              "factors": [], "p_play": 0.0, "expected": 0.0} for p in bye]  # fmt: skip
    return rows, live.id
