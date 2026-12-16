"""The Tuesday retrain and its gate (P4 step 10b, ADR-076): train a candidate on everything
played so far, check it (`model.ml.gate`), and make it live or keep the current one.

The shift check compares each position's average projection for the latest week played, half
PPR, on the same player-games: against the live training, or against model 1.0.0 when nothing
is live yet (the first training on a new database). The owner can promote a training by hand
when a real change in the game trips the check (ADR-076).
"""

from __future__ import annotations

import asyncio
from typing import Any

import pandas as pd
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ModelTraining
from app.logging import get_logger
from app.model.ml.data import load_model_data
from app.model.ml.features import SKILL
from app.model.ml.gate import Verdict, decide
from app.model.ml.project import project
from app.model.ml.team import TEAM_POSITIONS, project_team, team_training_table
from app.model.ml.train import ModelSet, training_table
from app.model.scoring import REFERENCE_RULES
from app.scripts.backtest import walk_forward
from app.services.alerts import alert_owner
from app.services.history import load_stat_rows, scored_history
from app.services.trainings import latest_week_played, live_training, models_of, train_now

log = get_logger("model_gate")
KEY = ["gsis_id", "season", "week"]


async def latest_played(db: AsyncSession, season: int) -> tuple[int, int]:
    """(season, week) of the newest games with stats: last season's final week in preseason."""
    week = await latest_week_played(db, season)
    if week:
        return season, week
    return season - 1, await latest_week_played(db, season - 1)


async def week_rows(db: AsyncSession, season: int, week: int) -> pd.DataFrame:
    """Model features for every skill, kicker and defense game of (season, week)."""
    data = await load_model_data(db, [season - 1, season])

    def build() -> pd.DataFrame:
        tables = [training_table(data, [season])]
        tables += [team_training_table(data, [season], p) for p in TEAM_POSITIONS]
        return pd.concat([t.features[t.features["week"] == week] for t in tables],
                         ignore_index=True)  # fmt: skip

    return await asyncio.to_thread(build)


def ml_points(models: ModelSet, rows: pd.DataFrame) -> pd.DataFrame:
    """Half-PPR points per row; kicker and defense rows only when `models` has their models."""
    team = rows["position"].isin(TEAM_POSITIONS).to_numpy()
    has_team = any(p in TEAM_POSITIONS for p, _ in models.models)
    out = rows[~team][[*KEY, "position"]].assign(
        proj=project(models, rows[~team], REFERENCE_RULES)["points"].to_numpy()
    )
    if has_team and team.any():
        pts = project_team(models, rows[team], REFERENCE_RULES)["points"]
        out = pd.concat([out, rows[team][[*KEY, "position"]].assign(proj=pts.to_numpy())])
    return out.reset_index(drop=True)


async def v1_points(db: AsyncSession, season: int, week: int) -> pd.DataFrame:
    """Model 1.0.0's projections for (season, week), as the backtest makes them."""
    rows = await load_stat_rows(db, [season - 1, season])
    history = scored_history(rows, REFERENCE_RULES)
    out = await asyncio.to_thread(
        walk_forward, history, [season], positions=(*SKILL, *TEAM_POSITIONS)
    )
    out = out[out["week"] == week]
    return out[[*KEY, "position", "proj"]]


def averages(a: pd.DataFrame, b: pd.DataFrame) -> tuple[dict[str, float], dict[str, float]]:
    """Average projection per position for each, over the player-games both projected."""
    both = a.merge(b[[*KEY, "proj"]], on=KEY, suffixes=("_a", "_b"))
    g = both.groupby("position")
    a_avg, b_avg = g["proj_a"].mean(), g["proj_b"].mean()
    return ({str(k): float(v) for k, v in a_avg.items()},
            {str(k): float(v) for k, v in b_avg.items()})  # fmt: skip


async def run_gate(db: AsyncSession, candidate: ModelTraining) -> Verdict:
    """Check `candidate` and record the outcome on its row (and the retired live one)."""
    live = await live_training(db)
    season, week = await latest_played(db, candidate.data_season)
    rows = await week_rows(db, season, week)
    models = models_of(candidate)
    mine = await asyncio.to_thread(ml_points, models, rows)
    if live is None:
        ref = await v1_points(db, season, week)
    else:
        ref = await asyncio.to_thread(ml_points, models_of(live), rows)
    new_avg, ref_avg = averages(mine, ref)
    same_held_back = live is not None and live.data_season == candidate.data_season
    verdict = decide(
        models,
        holdout=candidate.holdout,
        live_holdout=live.holdout if same_held_back and live else None,
        new_avg=new_avg,
        ref_avg=ref_avg,
        first=live is None,
    )
    candidate.gate = {"passed": verdict.passed, "reasons": list(verdict.reasons),
                      "week": [season, week], "live_before": live.id if live else None,
                      **verdict.details}  # fmt: skip
    if verdict.passed:
        if live is not None:
            live.status = "retired"
        candidate.status = "live"
    else:
        candidate.status = "rejected"
    await db.commit()
    log.info("model_gate", training_id=candidate.id, passed=verdict.passed,
             reasons=list(verdict.reasons))  # fmt: skip
    return verdict


async def retrain(db: AsyncSession) -> dict[str, Any]:
    """The Tuesday job's body: train, gate, alert the owner on a failure."""
    candidate = await train_now(db)
    verdict = await run_gate(db, candidate)
    if not verdict.passed:
        await alert_owner(
            f"Sunday War Room: training {candidate.id} not promoted",
            "The Tuesday model training failed its checks and the previous model stays live:\n- "
            + "\n- ".join(verdict.reasons)
            + f"\n\nIf this is a real change in the game, promote it: "
            f"python -m app.scripts.trainings promote {candidate.id}",
        )
    return {"training_id": candidate.id, "passed": verdict.passed, "reasons": list(verdict.reasons)}


async def promote(db: AsyncSession, training_id: int) -> ModelTraining:
    """Make a training live by hand (the owner overriding the gate); the live one retires."""
    row = await db.get(ModelTraining, training_id)
    if row is None:
        raise ValueError(f"no training {training_id}")
    await db.execute(
        update(ModelTraining)
        .where(ModelTraining.method_version == row.method_version, ModelTraining.status == "live")
        .values(status="retired")
    )
    row.status = "live"
    row.gate = {**(row.gate or {}), "promoted_by_owner": True}
    await db.commit()
    return row


async def list_trainings(db: AsyncSession, limit: int = 10) -> list[ModelTraining]:
    rows = await db.scalars(select(ModelTraining).order_by(ModelTraining.id.desc()).limit(limit))
    return list(rows)
