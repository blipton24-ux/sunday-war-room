---
title: "Data ingestion, job queues and Redis"
date: 2026-11-08
tags: [concept, backend, jobs]
---
# Data ingestion, job queues and Redis

## What it is
**Ingestion** = getting outside data (Sleeper, nflverse, live scores) into your own database.

### The pieces
- **Redis:** a very fast in-memory data store. Here it holds the job to-do list.
- **ARQ:** a Python library that puts jobs on the Redis list, runs workers, schedules recurring jobs ("cron"), and **retries failures** automatically. Built for async Python, so it fits FastAPI.
- **Worker:** the No Huddle backend started in "worker mode." It shares all code with the API.

## Why we use it
### Three ways to do it
1. **Pass-through:** fetch from Sleeper on every page load and save nothing. Simple but slow and fragile, it hits rate limits, and the model can't work this way (it needs saved history).
2. **Scheduled cache:** a timer inside the backend runs syncs; pages read only the database. Fast, but jobs die if the program restarts, user-triggered refreshes make the user wait, and it struggles running many jobs on game day.
3. **Scheduled + job queue (No Huddle's choice):** jobs go into a **queue**, a to-do list. Separate **worker** processes take jobs off the list and run them.

### Side by side: "Refresh my league" on Sunday
```
Pass-through:  click → FastAPI → Sleeper (wait 1-3s) → page        (every view, every user)
Scheduled:     click → FastAPI runs the sync itself (wait) → page
Job queue:     click → FastAPI drops "sync league 10" into Redis → instantly shows "Syncing…"
                 worker picks it up → Sleeper → PostgreSQL → page updates
```

## Where it lives in the code
### No Huddle's jobs
Jobs live in `api/app/jobs/`; their times are set in `api/app/worker.py`. The full timetable is in [Architecture](../Specs/Architecture.md#scheduled-jobs).

| Job | Trigger | Why it exists |
|---|---|---|
| `sync_league_job`, `sync_all_leagues` | User connects or refreshes; hourly | Rosters and scores, then projections (never after a player's kickoff) |
| `live_update_job` | Every minute | Live scores and clocks; does nothing when no game is near |
| `late_injury_job` | Every 15 minutes | Players ruled out just before kickoff |
| `news_job` | Every 3 hours | Player notes |
| `ingest_nflverse_job` | Daily | Last week's stats, lines, injury reports |
| `retrain_model_job` | Tuesday, after the stats load | A fresh model, live only if it passes the gate |
| *Push alerts* (P8), *news search* (P5) | Planned | |

### Three things that make it safe
- **Doing it twice is harmless.** Every job writes "this is the value now", so a retry can't double anything.
- **One at a time per league.** A refresh while a sync is already queued returns the running job instead of starting another.
- **A dead worker can't block the next run.** A run past its time limit is marked failed when read ([ADR-086](../Decisions/ADR-086-Stale-Job-Runs-Expire-On-Read.md)).

Related: [ADR-016](../Decisions/ADR-016-Ingestion-Job-Queue.md) · [Backend Basics](Backend-Basics.md) · [Architecture](../Specs/Architecture.md)
