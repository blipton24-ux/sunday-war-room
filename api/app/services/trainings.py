"""Training the ML model on everything played so far, storing it and loading it back (P4 step
10a, ADR-073).

A training is stored as a `model_trainings` row: the files `train.save` writes (zipped), the
newest games it learned from, and each model's held-back score, which the Tuesday gate compares
(step 10b, ADR-076). New trainings start as "candidate"; only the gate makes one "live".
Training uses the same split as the four-season test (ADR-065): every season from the first
through last season, plus this season's weeks played so far.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import ModelTraining, PlayerWeekStats
from app.logging import get_logger
from app.model.ml.data import load_model_data
from app.model.ml.team import train_with_team
from app.model.ml.train import METHOD_VERSION, ModelSet, from_bytes, to_bytes
from app.sources.nflverse import current_season

log = get_logger("trainings")


async def latest_week_played(db: AsyncSession, season: int) -> int:
    """The newest week of `season` with stats loaded; 0 before the first game."""
    week = await db.scalar(
        select(func.max(PlayerWeekStats.week)).where(PlayerWeekStats.season == season)
    )
    return int(week or 0)


async def train_now(db: AsyncSession, season: int | None = None) -> ModelTraining:
    """Train on every game played so far and store the result as a candidate."""
    season = season or current_season()
    return await train_through(db, season, await latest_week_played(db, season))


async def train_through(
    db: AsyncSession, season: int, week: int, status: str = "candidate"
) -> ModelTraining:
    """Train on every earlier season plus this one's games through `week` (0: none of them)."""
    first = get_settings().nflverse_first_season
    data = await load_model_data(db, list(range(first, season + 1)))
    models = await asyncio.to_thread(train_with_team, data, first, season, (season, week + 1))
    return await store(db, models, season, week, status)


async def store(
    db: AsyncSession, models: ModelSet, season: int, week: int, status: str = "candidate"
) -> ModelTraining:
    blob = await asyncio.to_thread(to_bytes, models)
    row = ModelTraining(
        method_version=METHOD_VERSION,
        data_season=season,
        data_week=week,
        status=status,
        holdout={f"{p}/{t}": float(m.holdout_score) for (p, t), m in models.models.items()},
        size_bytes=len(blob),
        files=blob,
    )
    db.add(row)
    await db.commit()
    log.info("model_trained", training_id=row.id, season=season, week=week, size_bytes=len(blob))
    return row


async def live_training(
    db: AsyncSession, method_version: str = METHOD_VERSION
) -> ModelTraining | None:
    """The newest training the gate made live for this method, if any."""
    return await db.scalar(
        select(ModelTraining)
        .where(ModelTraining.method_version == method_version, ModelTraining.status == "live")
        .order_by(ModelTraining.trained_at.desc(), ModelTraining.id.desc())
        .limit(1)
    )


@lru_cache(maxsize=4)
def _models(training_id: int, blob: bytes) -> ModelSet:
    return from_bytes(blob)


def models_of(training: ModelTraining) -> ModelSet:
    """A stored training's models, unpacked once per process (a training never changes)."""
    return _models(training.id, training.files)
