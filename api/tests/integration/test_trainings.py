"""Model trainings stored in the database (P4 step 10a, ADR-073)."""

import pandas as pd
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
