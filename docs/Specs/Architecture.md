---
title: "Architecture"
date: 2026-11-08
tags: [spec, architecture]
---
# Architecture

## Purpose
How No Huddle's services fit together, what each one is responsible for, and where the backend code lives.

## System diagram
```
                         ┌──────────────────────────────┐
  Phone / browser ──────▶│ web: Next.js (TypeScript)    │  screens + sign-in (Better Auth);
                         │                              │  /api/v1/* pass-through adds token
  (PWA, service worker)  └──────────────┬───────────────┘
                                        │ REST /api/v1 (generated TS client) + signed token
                         ┌──────────────▼───────────────┐
                         │ api: FastAPI (Python)        │  verifies token, scopes by user_id,
                         │                              │  reads DB, enqueues jobs
                         └───────┬──────────────┬───────┘
                                 │              │ enqueue
                         ┌───────▼──────┐  ┌────▼───────┐
                         │ db: Postgres │  │ redis      │  job queue
                         │ + pgvector   │  └────┬───────┘
                         └───────▲──────┘       │ dequeue
                                 │       ┌──────▼──────────────────────────┐
                                 └───────│ worker: ARQ (same Python code)  │
                                         │ adapters · nflverse · model ·   │
                                         │ ML training · live scores ·     │
                                         │ injuries · news · (P8 push)     │
                                         └──────┬──────────────────────────┘
                                                ▼
                        Sleeper API · ESPN API (leagues, scoreboard, injuries, player news) ·
                        nflverse files (stats, lines, depth charts, play-by-play) · (P7 Yahoo) · (P5 Claude API)
```

## Responsibilities
| Service | Does | Never does |
|---|---|---|
| web | Render screens, sign-in UI, call the API | Touch the DB or third-party APIs |
| api | Auth check, tenant scoping, read DB, enqueue jobs, (P5) run the agent loop | Call platforms during a request (except via jobs) |
| worker | All external fetching, projections, weekly model retraining, scheduled work | Serve HTTP |
| db | Source of truth | — |
| redis | Job queue (and later, rate-limit counters) | Hold anything that can't be lost |

## Scheduled jobs
What the worker does on its own (`api/app/worker.py`). Times are UTC unless noted. Locally the worker runs on game days only (`scripts/game-day.ps1`), until P8 gives it a server.

| Job | When | What it does |
|---|---|---|
| `sync_all_leagues` | Hourly, at :05 | Leagues from Sleeper and ESPN, then projections, then a snapshot of each followed lineup and its calls ([ADR-156](../Decisions/ADR-156-P6-Lineup-Calls-Replayed-Then-Saved.md)) |
| `live_update_job` | Every minute | Scores and clocks; returns at once unless a game is near or live |
| `late_injury_job` | Every 15 minutes | ESPN's inactives for teams kicking off soon ([ADR-074](../Decisions/ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md)) |
| `news_job` | Every 3 hours, at :40 | Player notes, archived ([ADR-083](../Decisions/ADR-083-P4-Player-News-For-Every-Player-Archived.md)) |
| `scheduled_players_sync` | Daily 09:15; Sunday 11:45 Eastern | Sleeper's player list and injury statuses |
| `return_dates_job` | Daily 09:50 | ESPN's expected return dates ([ADR-089](../Decisions/ADR-089-P4-Return-Dates-Only-Extend.md)) |
| `ingest_nflverse_job` | Daily 10:00 | Stats, lines, injury reports, depth charts; Tuesday's run queues the retrain ([ADR-076](../Decisions/ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md)) |

On demand: connecting Sleeper or ESPN, checking an ESPN link, refreshing one league, training and retraining. A run that dies is marked failed when it is next read, so it can't block the following one ([ADR-086](../Decisions/ADR-086-Stale-Job-Runs-Expire-On-Read.md)).

## Backend code layout
```
api/app/
  main.py              FastAPI app + routers
  worker.py            ARQ WorkerSettings (jobs + cron)
  config.py            settings from environment variables
  crypto.py            encrypts the ESPN cookies (ADR-052)
  db/                  SQLAlchemy models, session (migrations: api/alembic)
  auth/                token verification, current_user, ownership helpers
  adapters/            base.py (LeagueAdapter), sleeper.py, espn.py, registry.py, (P7 yahoo.py)
  sources/             one module per outside feed: nflverse, ESPN scoreboard, injuries, news
  model/               pure functions: scoring, ranges, lineup, win probability, rest of season,
                       waivers and trade value, the 1.0.0 method, backtest comparison
  model/ml/            feature tables, XGBoost training, stats-then-score projection,
                       kickers and defenses (team.py), explanations, rest of season
  services/            orchestration: sync, projections, trainings, model gate, news, live,
                       and one per screen (home, views, player_sheet, waivers, trades, rankings), lineup_log (the saved calls)
  routers/             HTTP endpoints, thin
  jobs/                ARQ job functions calling services
  scripts/             backtests and evaluations, trainings, catch-up, OpenAPI export, key rotation
```
**Pure model code** (no I/O) is separate from fetching and storage, so it's easy to unit test (a [lesson from the old project](../Lessons-from-Old-Projects.md)).

## The projection model's moving parts
The model is a machine-learning pipeline ([ADR-060](../Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md)): the daily nflverse ingest stores stats, lines and injury reports → one feature builder turns stored history into a player-week table (the same code for the backtest and the live compute) → XGBoost models predict each stat → league scoring turns stats into points → projections are stored per scoring setup and frozen at kickoff. Every Tuesday a worker job retrains the models after the stats load; the new training goes live only if it is complete, not worse on its held-back season and shows no sudden shift at a position ([ADR-076](../Decisions/ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md)). Trainings are stored in the database, not in files ([ADR-073](../Decisions/ADR-073-P4-Model-Trainings-In-The-Database.md)). A new model version can run in shadow beside the live one, computed and graded but never shown ([ADR-081](../Decisions/ADR-081-P4-Going-Live-In-Shadow-Mode.md)). How it is graded: [Backtesting and measuring](../Concepts/Backtesting-and-Measuring.md).

## Cross-cutting rules
- **One module per external source**; only it knows that source's URLs and formats.
- **Fail loudly on upstream schema changes**, softly on legitimately missing values.
- **Projections freeze at kickoff**, and every stored projection carries `model_version`.
- **No leakage:** anything that feeds a projection is known before that week's kickoff; a unit test enforces it.
- **Configuration by environment variables** (12-factor style); `.env.example` documents them.
- **Structured logs** with request/job ids; a `/health` endpoint per service.

Related: [Data Model](Data-Model.md) · [API](API.md) · [ADR-013](../Decisions/ADR-013-Backend-FastAPI.md) · [ADR-016](../Decisions/ADR-016-Ingestion-Job-Queue.md)
