"""ARQ worker: the second mode of the api/ codebase (ADR-013, ADR-016).

Run with:  arq app.worker.WorkerSettings
"""

from __future__ import annotations

from typing import Any, ClassVar

from arq import cron, func
from arq.connections import RedisSettings
from arq.typing import WorkerCoroutine
from arq.worker import Function

from app.adapters.espn import EspnHttp, adapter_factory
from app.adapters.sleeper import SleeperAdapter
from app.config import get_settings
from app.db.session import get_engine, get_sessionmaker
from app.jobs.league_jobs import (
    connect_espn,
    connect_sleeper,
    fill_in_past_weeks_job,
    late_injury_job,
    live_update_job,
    news_job,
    probe_espn,
    return_dates_job,
    scheduled_players_sync,
    sync_all_leagues,
    sync_league_job,
    sync_players_job,
)
from app.jobs.model_jobs import retrain_model_job, train_model_job
from app.jobs.nfl_jobs import enqueue_initial_ingest, ingest_nflverse_job
from app.jobs.tracking import JOB_TIMEOUT, MAX_TRIES, TRAIN_TIMEOUT
from app.logging import configure_logging, get_logger

settings = get_settings()
log = get_logger("worker")


async def startup(ctx: dict[str, Any]) -> None:
    configure_logging(settings.log_level, json=settings.environment != "development")
    ctx["sessionmaker"] = get_sessionmaker()
    ctx["adapters"] = {"sleeper": SleeperAdapter()}
    # ESPN adapters are built per user (their cookies); one HTTP client serves them all.
    ctx["espn_http"] = EspnHttp()
    ctx["adapter_factories"] = {"espn": adapter_factory(ctx["espn_http"])}
    if await enqueue_initial_ingest(ctx):
        log.info("initial_nflverse_ingest_queued")
    log.info("worker_started")


async def shutdown(ctx: dict[str, Any]) -> None:
    await ctx["adapters"]["sleeper"].aclose()
    await ctx["espn_http"].aclose()
    await get_engine().dispose()


class WorkerSettings:
    functions: ClassVar[list[WorkerCoroutine | Function]] = [
        connect_espn,
        connect_sleeper,
        probe_espn,
        live_update_job,
        sync_league_job,
        fill_in_past_weeks_job,
        sync_players_job,
        ingest_nflverse_job,
        func(train_model_job, timeout=TRAIN_TIMEOUT),
        func(retrain_model_job, timeout=TRAIN_TIMEOUT),
    ]
    cron_jobs: ClassVar[list[Any]] = (
        []
        if not settings.cron_enabled
        else [
            cron(sync_all_leagues, minute=5, run_at_startup=False),  # hourly, at :05
            # Every minute; returns at once unless an NFL game is about to start or is live.
            cron(live_update_job, unique=True, timeout=50),
            # The player list: daily at 09:15 UTC, but Sunday at 11:45 Eastern after the 1 PM
            # inactives (ADR-074); the job checks which is due (daylight saving moves the hour).
            cron(scheduled_players_sync, hour={9, 15, 16}, minute={15, 45}),
            # Every 15 minutes: game-day statuses for teams kicking off within two hours.
            cron(late_injury_job, minute={0, 15, 30, 45}, unique=True, timeout=600),
            # Every 3 hours: Rotowire notes for every projected player (ADR-083).
            cron(news_job, hour=set(range(0, 24, 3)), minute=40, unique=True, timeout=600),
            # Daily, after the morning player list: ESPN's expected return dates (ADR-089).
            cron(return_dates_job, hour={9}, minute=50, unique=True, timeout=600),
            # Daily: nflverse publishes stats overnight after games (Tuesday run catches MNF).
            cron(ingest_nflverse_job, hour={10}, minute=0),
        ]
    )
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    max_tries = MAX_TRIES  # transient failures retry with backoff (app/jobs/tracking.py)
    job_timeout = JOB_TIMEOUT  # the stale rule (tracking.stale_after) builds on these limits
    keep_result = 3600
