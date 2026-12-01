"""Model 2.0.0 in shadow mode (P4 step 10c, ADR-081): projected beside 1.0.0 for exactly the same
players, weeks and scoring, stored as its own `model_version` rows, frozen at kickoff and graded,
while the screens keep showing 1.0.0 until the owner ships 2.0.0 (step 11).

QB, RB, WR and TE come from the live training (`model_trainings`, ADR-073/076), ranged by the
league's scoring family (ADR-079); kickers and defenses keep 1.0.0's numbers under the 2.0.0
label until step 12. Nothing here may disturb 1.0.0: the caller runs it in a savepoint.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, Player
from app.logging import get_logger
from app.model.distribution import apply_range, load_ranges
from app.model.ml.data import load_model_data
from app.model.ml.features import SKILL, build_features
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
) -> list[dict[str, Any]]:
    """2.0.0 rows for skill players with a game: points as if he plays (ADR-068), the range for
    the league's scoring family, the chance he plays and the chance-weighted value."""
    if targets.empty:
        return []
    out = project(models, features, rules)
    ranges = load_ranges(METHOD_VERSION).for_rules(rules)
    rows = []
    for t, (_, r) in zip(targets.to_dict("records"), out.iterrows(), strict=True):
        p10, p50, p90 = apply_range(float(r["points"]), str(t["position"]), ranges)
        rows.append({"player_id": int(t["player_id"]), "points": float(r["points"]),
                     "p10": p10, "p50": p50, "p90": p90, "factors": [],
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
        features = build_features(data, targets[["gsis_id", "season", "week", "position", "team",
                                                 "opponent"]])  # fmt: skip
        live_status = targets[["injury_status", "depth_chart_order"]].reset_index(drop=True)
        features = pd.concat([features.reset_index(drop=True), live_status], axis=1)
        rows += ml_rows(models_of(live), features, targets, league.scoring_rules)
    rows += [{"player_id": p.id, "points": 0.0, "p10": 0.0, "p50": 0.0, "p90": 0.0,
              "factors": [], "p_play": 0.0, "expected": 0.0} for p in bye]  # fmt: skip
    rows += kept_rows(v1_result)
    return rows, live.id
