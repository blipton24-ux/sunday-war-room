---
title: "ADR-086: A job run past its time limit is treated as dead, checked when it is read"
date: 2026-12-05
tags: [adr, platform, worker, reliability]
status: accepted
---
# ADR-086: A job run past its time limit is treated as dead, checked when it is read

## Context
Every background job has a row in `sync_runs` that moves `queued` → `running` → `done`/`failed`; only the worker writes the last step. When the worker stopped partway through one ESPN league's sync on 2026-11-14, its row said `running` for two weeks (backlog P-28). Three places treat a `queued`/`running` row as "already in flight": the Refresh and Follow buttons (`_enqueue_sync`), the hourly sync (`sync_all_leagues`), and the "syncing" label (`_latest_sync_status`). So every refresh returned the dead run, the screen said "syncing", and nothing synced until the row was fixed by hand.

## Options considered
**The same example:** that league's run, created 2026-11-14 and never finished.

| Option | That league fixed after | Works with the worker down | Safe with two workers |
|---|---|---|---|
| **A on read: clear dead runs right before any "in flight?" check** | the first look past the limit | yes | yes |
| B sweep at worker start: fail every queued/running run | the next worker restart | no | no (a starting worker fails the other's live jobs) |
| C a timer job every 15 minutes | 15 minutes, if the worker is up | no | yes |

## Decision
Owner, 2026-12-05: **A.** A run is dead when it is still `queued` or `running` longer than `stale_after(kind)` after it was created: every try at its full timeout (`JOB_TIMEOUT` 600 s, `TRAIN_TIMEOUT` 1800 s for `train_model`/`retrain_model`) times `MAX_TRIES`, plus the 15 s and 30 s retry waits, plus 10 minutes for time spent waiting in the queue. That is about 41 minutes for a sync and 1 hour 41 minutes for a training (the owner wrote `stale_after`). The check runs in `_enqueue_sync`, `sync_all_leagues`, `_latest_sync_status` and `GET /jobs/{id}`. A dead run is marked `failed` with the error "Stale: no finish within N minutes".

Second choice, owner, 2026-12-05: a dead run's **`finished_at` stays empty** (we never saw it finish). With `finished_at = now`, the Refresh rate limit read the expiry as a sync that had just finished and refused the first refresh after it (the integration test caught this). The alternatives were skipping errors starting with "Stale" in the rate limit (fragile: tied to the message wording) and writing created + limit (a made-up time).

## Why
Option A is the only one that fixes the failure that happened (the worker was down), it needs no extra process that could itself stop running, and it stays correct when more than one worker runs after deploy (P8). The limits are built from the worker's own timeouts, now defined once in `app/jobs/tracking.py`, so they move together.

## Trade-offs accepted
If a worker comes back after a run was marked dead, ARQ may still re-run that job, so the old and new syncs can overlap once; a league sync run twice in a row gives the same result (tested), but two at the same moment have not been tested. A dead run's row is only corrected when something reads it.

## Result
`app/jobs/tracking.py` (`ACTIVE`, `JOB_TIMEOUT`, `TRAIN_TIMEOUT`, `stale_after`, `is_stale`, `expire_if_stale`, `expire_stale_runs`), callers in `app/routers/leagues.py`, `app/routers/jobs.py`, `app/jobs/league_jobs.py`; tests `tests/unit/test_stale_runs.py` (a healthy job is never called dead; a dead one clears within 6 hours) and integration tests for Refresh, the job poll and the hourly sync.

Related: [ADR-016](ADR-016-Ingestion-Job-Queue.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
