"""Model 2.0.0 in shadow mode (P4 step 10c, ADR-081): projected beside 1.0.0 for exactly the same
players, weeks and scoring, stored as its own `model_version` rows, frozen at kickoff and graded,
while the screens keep showing 1.0.0 until the owner ships 2.0.0 (step 11).

QB, RB, WR and TE come from the live training (`model_trainings`, ADR-073/076), ranged by the
league's scoring family (ADR-079); kickers and defenses keep 1.0.0's numbers under the 2.0.0
label until step 12. Nothing here may disturb 1.0.0: the caller runs it in a savepoint.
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
from app.model.ml.train import METHOD_VERSION, ModelSet
from app.services.late_injuries import effective_status
from app.services.trainings import live_training, models_of

log = get_logger("shadow")
KEPT_FROM_1_0_0 = ("K", "DEF")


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


def kept_rows(v1_result: pd.DataFrame) -> list[dict[str, Any]]:
    """Kickers and defenses: 1.0.0's numbers, carried under the 2.0.0 label until step 12."""
    if v1_result.empty or "position" not in v1_result.columns:
        return []
    kept = v1_result[v1_result["position"].isin(KEPT_FROM_1_0_0)]
    return [{"player_id": int(r["player_id"]), "points": float(r["points"]), "p10": float(r["p10"]),
             "p50": float(r["p50"]), "p90": float(r["p90"]), "factors": [], "p_play": None,
             "expected": None} for r in kept.to_dict("records")]  # fmt: skip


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
    skill = [p for p in players if p.position in SKILL and p.gsis_id]
    playing = [p for p in skill if (p.nfl_team or "") in opponents]
    bye = [p for p in skill if (p.nfl_team or "") not in opponents]
    targets = pd.DataFrame(
        [{"player_id": p.id, "gsis_id": p.gsis_id, "season": season, "week": week,
          "position": p.position, "team": p.nfl_team, "opponent": opponents[p.nfl_team or ""],
          "injury_status": effective_status(p, season, week),
          "depth_chart_order": p.depth_chart_order}
         for p in playing]
    )  # fmt: skip
    rows: list[dict[str, Any]] = []
    if not targets.empty:
        data = await load_model_data(db, [season - 1, season])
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
    rows += kept_rows(v1_result)
    return rows, live.id
