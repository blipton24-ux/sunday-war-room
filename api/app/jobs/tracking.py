"""`sync_runs` bookkeeping shared by the API (creates a run when it enqueues) and the worker
(marks it running / done / failed). The UI reads job status from here, not from Redis, so
status survives Redis restarts and is scoped to the user who asked."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from arq import Retry
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.base import (
    AdapterError,
    AdapterSchemaError,
    AuthRequired,
    CredentialsInvalid,
    NotFoundOnPlatform,
    UnsupportedLeague,
)
from app.db.models import SyncRun
from app.logging import get_logger

log = get_logger("jobs")


def new_job_id() -> str:
    return uuid.uuid4().hex


async def create_run(
    db: AsyncSession,
    kind: str,
    *,
    league_id: int | None = None,
    requested_by: int | None = None,
    job_id: str | None = None,
) -> SyncRun:
    run = SyncRun(
        kind=kind,
        job_id=job_id or new_job_id(),
        league_id=league_id,
        requested_by=requested_by,
        status="queued",
    )
    db.add(run)
    await db.commit()
    return run


MAX_TRIES = 3
# A run in one of these states blocks a second run of the same job (no duplicate work).
ACTIVE = ("queued", "running")
# Worker job limits, kept here so the stale rule below can see them (app/worker.py uses them).
JOB_TIMEOUT = 600  # seconds per try, the worker default
TRAIN_TIMEOUT = 1800  # seconds per try for model training: a few minutes normally


def stale_after(kind: str) -> timedelta:
    """How long after it was created a run of this kind can still be alive (P-28).

    A worker that dies mid-job never marks its run done or failed, so the run would block
    that job forever. Past this age the run is treated as dead. Too short and a slow but
    healthy job gets marked failed (and a second copy starts); too long and a dead one
    blocks refreshes for that long.
    """
    per_try = TRAIN_TIMEOUT if kind in ("train_model", "retrain_model") else JOB_TIMEOUT
    longest = MAX_TRIES * per_try + 15 + 30
    return timedelta(seconds=longest) + timedelta(minutes=10)


def is_stale(run: SyncRun, now: datetime) -> bool:
    return run.status in ACTIVE and now - run.created_at > stale_after(run.kind)


def _mark_stale(run: SyncRun) -> None:
    limit = int(stale_after(run.kind).total_seconds() // 60)
    # finished_at stays empty: we never saw it finish. A "now" there would make the Refresh
    # rate limit think a sync just ran and refuse the first refresh after the dead one.
    run.status = "failed"
    run.error = f"Stale: no finish within {limit} minutes (the worker likely stopped mid-job)"
    log.warning("job_stale", run_id=run.id, kind=run.kind, created_at=str(run.created_at))


async def expire_if_stale(db: AsyncSession, run: SyncRun) -> bool:
    """Mark one run failed if it is past its time limit; True if it was."""
    now = datetime.now(UTC)
    if not is_stale(run, now):
        return False
    _mark_stale(run)
    await db.commit()
    return True


async def expire_stale_runs(
    db: AsyncSession, *, kind: str | None = None, league_id: int | None = None
) -> int:
    """Mark every queued/running run past its time limit failed (optionally one kind/league).

    Called right before code asks "is one already in flight?", so a dead run can't block new
    work even while the worker is down. Returns how many were expired.
    """
    query = select(SyncRun).where(SyncRun.status.in_(ACTIVE))
    if kind is not None:
        query = query.where(SyncRun.kind == kind)
    if league_id is not None:
        query = query.where(SyncRun.league_id == league_id)
    now = datetime.now(UTC)
    stale = [run for run in (await db.scalars(query)).all() if is_stale(run, now)]
    for run in stale:
        _mark_stale(run)
    if stale:
        await db.commit()
    return len(stale)


def is_transient(exc: BaseException) -> bool:
    """Worth retrying: the platform was down or slow.

    Not: bad input, a changed format, or a refusal (private league, expired cookies, a league
    type we don't support): retrying those only repeats the same answer.
    """
    return isinstance(exc, AdapterError) and not isinstance(
        exc,
        AdapterSchemaError
        | NotFoundOnPlatform
        | AuthRequired
        | CredentialsInvalid
        | UnsupportedLeague,
    )


async def run_tracked(
    sessionmaker: async_sessionmaker[AsyncSession],
    run_id: int,
    body: Callable[[AsyncSession], Awaitable[dict[str, Any] | None]],
    *,
    job_try: int = 1,
) -> dict[str, Any] | None:
    """Run a job body with its sync_run marked running -> done/failed.

    Transient failures go back to "queued" and ask ARQ to retry with backoff (15s, 30s);
    after MAX_TRIES, or for permanent errors, the run is marked failed.
    """
    async with sessionmaker() as db:
        run = await db.get(SyncRun, run_id)
        if run is None:
            raise LookupError(f"sync_run {run_id} not found")
        structlog.contextvars.bind_contextvars(job_id=run.job_id, kind=run.kind)
        run.status, run.started_at, run.error = "running", datetime.now(UTC), None
        await db.commit()

    try:
        async with sessionmaker() as db:
            result = await body(db)
    except Exception as exc:
        retry = is_transient(exc) and job_try < MAX_TRIES
        async with sessionmaker() as db:
            run = await db.get(SyncRun, run_id)
            assert run is not None
            run.status = "queued" if retry else "failed"
            run.finished_at = None if retry else datetime.now(UTC)
            run.error = f"{type(exc).__name__}: {exc}"[:2000]
            await db.commit()
        if retry:
            log.warning("job_retry", run_id=run_id, job_try=job_try, error=str(exc))
            raise Retry(defer=15 * job_try) from exc
        log.exception("job_failed", run_id=run_id)
        raise

    async with sessionmaker() as db:
        run = await db.get(SyncRun, run_id)
        assert run is not None
        run.status, run.finished_at, run.result = "done", datetime.now(UTC), result
        await db.commit()
    log.info("job_done", run_id=run_id)
    return result
