"""ARQ jobs for the ML model (P4 step 10): train on everything played so far (ADR-073), and
the Tuesday retrain through the gate (ADR-076)."""

from __future__ import annotations

from typing import Any

from app.jobs.tracking import create_run, run_tracked
from app.services.model_gate import retrain
from app.services.trainings import train_now

Ctx = dict[str, Any]
TRAIN_TIMEOUT = 1800  # seconds: a full training takes a few minutes; the default is 600


async def train_model_job(ctx: Ctx, run_id: int | None = None) -> Any:
    """Train a candidate on every game so far and store it (`model_trainings`). The Tuesday
    gate (step 10b) decides whether it goes live; this job never changes the live model."""
    sm = ctx["sessionmaker"]
    if run_id is None:
        async with sm() as db:
            run_id = (await create_run(db, "train_model")).id

    async def body(db: Any) -> dict[str, Any]:
        row = await train_now(db)
        return {"training_id": row.id, "data_season": row.data_season,
                "data_week": row.data_week, "size_bytes": row.size_bytes}  # fmt: skip

    return await run_tracked(sm, run_id, body, job_try=ctx.get("job_try", 1))


async def retrain_model_job(ctx: Ctx, run_id: int | None = None) -> Any:
    """Train a candidate and run the gate: it goes live, or the current model stays and the
    owner is alerted. Queued by the Tuesday nflverse refresh once it succeeds."""
    sm = ctx["sessionmaker"]
    if run_id is None:
        async with sm() as db:
            run_id = (await create_run(db, "retrain_model")).id

    async def body(db: Any) -> dict[str, Any]:
        return await retrain(db)

    return await run_tracked(sm, run_id, body, job_try=ctx.get("job_try", 1))
