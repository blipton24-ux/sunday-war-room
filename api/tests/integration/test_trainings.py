"""Model trainings stored in the database (P4 step 10a, ADR-073)."""

import pandas as pd
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ModelTraining
from app.model.ml.train import METHOD_VERSION, train_all
from app.services import trainings
from tests.unit.test_ml_train import TINY_GRID, table


async def test_a_stored_training_loads_back_and_only_the_gate_makes_one_live(
    db: AsyncSession,
) -> None:
    t = table()
    models = train_all(t, [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)
    row = await trainings.store(db, models, season=2022, week=0)
    assert row.status == "candidate" and row.method_version == METHOD_VERSION
    assert row.size_bytes == len(row.files) > 0
    assert set(row.holdout) == {f"WR/{name}" for (_, name) in models.models}

    # a fresh session reads the row back; its models predict exactly as before
    fetched = await db.get(ModelTraining, row.id)
    assert fetched is not None
    rows = t.seasons([2022]).features
    pd.testing.assert_frame_equal(trainings.models_of(fetched).predict(rows), models.predict(rows))

    # a new training is never live by itself
    assert await trainings.live_training(db) is None
    fetched.status = "live"
    newer = await trainings.store(db, models, season=2022, week=1)
    await db.commit()
    live = await trainings.live_training(db)
    assert live is not None and live.id == row.id and newer.status == "candidate"


async def test_latest_week_played_is_zero_before_the_first_game(db: AsyncSession) -> None:
    assert await trainings.latest_week_played(db, 2031) == 0


async def test_the_owner_can_promote_a_training_by_hand(db: AsyncSession) -> None:
    from app.services import model_gate

    t = table()
    models = train_all(t, [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)
    first = await trainings.store(db, models, season=2022, week=0)
    second = await trainings.store(db, models, season=2022, week=1)
    await model_gate.promote(db, first.id)
    await model_gate.promote(db, second.id)  # e.g. the gate rejected it by mistake
    await db.refresh(first)
    live = await trainings.live_training(db)
    assert live is not None and live.id == second.id and first.status == "retired"
    assert live.gate["promoted_by_owner"] is True
    assert [r.id for r in await model_gate.list_trainings(db)] == [second.id, first.id]


async def test_a_full_load_and_tuesdays_refresh_queue_a_training(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A new database gets 2.0.0 the same day; Tuesday's refresh retrains (ADR-076, ADR-081)."""
    from datetime import UTC, datetime
    from typing import Any

    from app.db.session import get_sessionmaker
    from app.jobs import nfl_jobs

    async def no_download(db: Any, seasons: Any) -> dict[str, Any]:
        return {}

    async def no_grading(db: Any, season: Any) -> int:
        return 0

    class Queue:
        def __init__(self) -> None:
            self.jobs: list[str] = []

        async def enqueue_job(self, name: str, **kw: Any) -> None:
            self.jobs.append(name)

    class Day(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> "Day":
            return cls(2026, 12, 3, 10, tzinfo=UTC)

    monkeypatch.setattr(nfl_jobs, "ingest_nflverse", no_download)
    monkeypatch.setattr(nfl_jobs, "grade_finished", no_grading)
    monkeypatch.setattr(nfl_jobs, "datetime", Day)
    queue = Queue()
    ctx = {"sessionmaker": get_sessionmaker(), "redis": queue}
    await nfl_jobs.ingest_nflverse_job(ctx)  # a Thursday's daily refresh: no training
    assert queue.jobs == []
    await nfl_jobs.ingest_nflverse_job(ctx, None, True)  # a full load: train now
    assert queue.jobs == ["retrain_model_job"]
