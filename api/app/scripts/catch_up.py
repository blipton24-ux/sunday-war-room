"""Catch up on scheduled jobs the worker missed while it was off (P-27, game-day mode).

python -m app.scripts.catch_up            # queue a sync for every followed league; the stats
                                         # ingest too if its daily 10:00 UTC run was missed

The worker's cron does not run missed jobs late, so `scripts/game-day.ps1 start` runs this once
the stack is up. The ingest it queues is the normal job: on a Tuesday (UTC) it queues the retrain
through the gate itself (ADR-076). League syncs refresh the player list when it is a day old.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from arq.connections import RedisSettings, create_pool
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import SyncRun
from app.db.session import get_engine, get_sessionmaker
from app.jobs.league_jobs import sync_all_leagues

INGEST_HOUR_UTC = 10  # app/worker.py: cron(ingest_nflverse_job, hour={10}, minute=0)


def last_scheduled_ingest(now: datetime) -> datetime:
    """The most recent 10:00 UTC at or before `now`."""
    today = now.replace(hour=INGEST_HOUR_UTC, minute=0, second=0, microsecond=0)
    return today if now >= today else today - timedelta(days=1)


def ingest_due(last_started: datetime | None, now: datetime) -> bool:
    """True when no ingest has started since the last scheduled one: the worker was off then."""
    return last_started is None or last_started < last_scheduled_ingest(now)


async def last_counted_ingest(db: AsyncSession) -> datetime | None:
    """When the newest ingest that counts was created. A failed run does not count (P-29):
    catch-up is run by hand, once per game-day start, so running it again after a failure is the
    retry. A queued or running one counts, so two catch-ups in a row queue it once."""
    return await db.scalar(
        select(func.max(SyncRun.created_at)).where(
            SyncRun.kind == "ingest_nflverse", SyncRun.status != "failed"
        )
    )


async def catch_up() -> dict[str, object]:
    now = datetime.now(UTC)
    redis = await create_pool(RedisSettings.from_dsn(get_settings().redis_url))
    try:
        ctx = {"sessionmaker": get_sessionmaker(), "redis": redis}
        leagues = await sync_all_leagues(ctx)
        async with get_sessionmaker()() as db:
            last = await last_counted_ingest(db)
        ingest = ingest_due(last, now)
        if ingest:
            # The id carries the time: a fixed id per day would let the queue ignore the retry
            # while it still holds the failed run's result.
            stamp = now.strftime("%Y-%m-%dT%H%M%S")
            await redis.enqueue_job("ingest_nflverse_job", _job_id=f"catch-up-ingest-{stamp}")
    finally:
        await redis.aclose()
        await get_engine().dispose()
    return {"league_syncs_queued": leagues, "ingest_queued": ingest}


def main() -> None:
    result = asyncio.run(catch_up())
    print(
        f"catch-up: {result['league_syncs_queued']} league sync(s) queued; "
        f"stats ingest {'queued' if result['ingest_queued'] else 'not needed (already ran)'}"
    )


if __name__ == "__main__":
    main()
