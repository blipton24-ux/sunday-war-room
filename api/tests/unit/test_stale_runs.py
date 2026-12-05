"""P-28: when a queued/running job run counts as dead (`tracking.stale_after`, `is_stale`)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.db.models import SyncRun
from app.jobs.tracking import (
    JOB_TIMEOUT,
    MAX_TRIES,
    TRAIN_TIMEOUT,
    is_stale,
    stale_after,
)

NOW = datetime(2026, 12, 6, 17, 0, tzinfo=UTC)
# Every kind of run the app creates (create_run callers).
KINDS = [
    "sync_league",
    "sleeper_connect",
    "espn_probe",
    "espn_connect",
    "ingest_nflverse",
    "train_model",
    "retrain_model",
]
TRAINING = {"train_model", "retrain_model"}


def run(kind: str, status: str, age: timedelta) -> SyncRun:
    return SyncRun(kind=kind, status=status, created_at=NOW - age)


@pytest.mark.parametrize("kind", KINDS)
def test_a_healthy_job_is_never_called_dead(kind: str) -> None:
    # Every try may use its whole timeout, plus the 15s and 30s retry waits: a run that old can
    # still be working, so the limit must be past it or a slow sync would start a second copy.
    per_try = TRAIN_TIMEOUT if kind in TRAINING else JOB_TIMEOUT
    longest_healthy = timedelta(seconds=MAX_TRIES * per_try + 15 + 30)
    assert stale_after(kind) > longest_healthy


@pytest.mark.parametrize("kind", KINDS)
def test_a_dead_job_stops_blocking_within_a_few_hours(kind: str) -> None:
    # The Rehe run blocked refreshes for two weeks; any limit should be hours, not days.
    assert stale_after(kind) <= timedelta(hours=6)


@pytest.mark.parametrize("status", ["queued", "running"])
def test_active_runs_past_the_limit_are_stale(status: str) -> None:
    limit = stale_after("sync_league")
    assert is_stale(run("sync_league", status, limit + timedelta(seconds=1)), NOW)
    assert not is_stale(run("sync_league", status, limit - timedelta(seconds=1)), NOW)


@pytest.mark.parametrize("status", ["done", "failed"])
def test_finished_runs_are_never_stale(status: str) -> None:
    assert not is_stale(run("sync_league", status, timedelta(days=30)), NOW)
