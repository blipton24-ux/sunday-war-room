---
title: "Data Model"
date: 2026-11-08
tags: [spec, database]
---
# Data Model

## Purpose
PostgreSQL via SQLAlchemy, with schema changes only through Alembic ([ADR-015](../Decisions/ADR-015-Database-PostgreSQL.md)). This note lists the tables that exist today with the fields worth knowing; the exact columns are in `api/app/db/models.py`.

## Accounts (Better Auth-managed + ours, [ADR-035](../Decisions/ADR-035-Auth-Better-Auth.md))
| Table | Key fields | Notes |
|---|---|---|
| `users` | id, email, name, image, `plan` (default `free`), preview_model, created_at | `plan` leaves room for a paid tier ([ADR-011](../Decisions/ADR-011-Monetization.md)). `preview_model`: the app owner's switch to see a model still in shadow ([ADR-081](../Decisions/ADR-081-P4-Going-Live-In-Shadow-Mode.md)) |
| `accounts`, `sessions`, `verifications` | Better Auth's shape, snake_case (`npm run auth:schema` in web/) | Google sign-in links, browser sessions, magic-link tokens; `users.id` stays an integer |

## Platform connections (per user)
| Table | Key fields | Notes |
|---|---|---|
| `platform_accounts` | id, user_id → users, platform (`sleeper`/`espn`/`yahoo`), external_user_id, display_name, credentials_encrypted, status (`ok` / `pending` / `needs_reconnect`), credentials_checked_at | Sleeper needs only a username/id. ESPN cookies are stored Fernet-encrypted ([ADR-052](../Decisions/ADR-052-Credential-Encryption.md)); never returned, logged or queued |
| `league_memberships` | id, user_id, league_id → leagues, my_team_id → teams, platform_account_id → platform_accounts | Which leagues a user follows, and which team is theirs. **The tenant boundary.** `platform_account_id`: whose login reads a private league for this user (their own, never a league-mate's) |

## Leagues (shared: one row per real platform league)
| Table | Key fields | Notes |
|---|---|---|
| `leagues` | id, platform, external_id, season, name, avatar_url, scoring_rules (JSONB), **scoring_key**, roster_slots (JSONB), current_week, final_through_week, last_synced_at, **waiver_rules** (JSONB), **season_rules** (JSONB), `off_season`, `results_read_at` | Unique (platform, external_id, season). The rules are the league's waiver type, budget, claim window, playoffs and trade deadline ([ADR-046](../Decisions/ADR-046-Any-League-Settings.md)). `final_through_week`: past weeks up to here are synced for good, so a week the app missed is fetched later ([ADR-145](../Decisions/ADR-145-P6-Polish-After-The-First-Screens.md)). `off_season` (default false), set by each sync: this league's NFL regular season isn't being played. `results_read_at`: for playoff odds |
| `teams` | id, league_id, external_id, owner_external_id, name, owner_name, avatar_url, wins, losses, ties, waiver_position, waiver_budget_used, `points_for`, `division` | One fantasy team. `points_for` (points scored in the standings games, default 0) and `division` (empty without divisions) are for playoff odds |
| `league_transactions` | id, league_id, external_id, kind, status, week, created_at, adds (JSONB), drops (JSONB), waiver_bid | P2: who was dropped when, so waivers can say who is still on waivers. This and last week, refreshed on every sync |
| `lineup_snapshots` | team_id, week, taken_at, starters (JSONB: slot, player_id), calls (JSONB: slot, in, out, gain; out null = empty slot), locked (JSONB: players whose game had started) | P6: a team's lineup and the app's calls on it, a new row whenever one of them changes, never edited ([ADR-156](../Decisions/ADR-156-P6-Lineup-Calls-Replayed-Then-Saved.md)). What a call was worth is worked out when grading |
| `roster_entries` | id, team_id, week, player_id, slot (QB/RB/FLEX/BN/IR…), is_starter | Weekly snapshot |
| `matchups` | id, league_id, week, home_team_id, away_team_id, home_score, away_score, home_player_points, away_player_points (JSONB), updated_at | The platform's own scores and points per player, updated during games |
| `league_schedule` | id, league_id → leagues, week, home_team_id → teams, away_team_id → teams (may be empty) | The regular season's pairings, played or not, for [playoff odds](Playoff-Odds.md); no scores. Unique (league_id, week, home_team_id); rows go when the league or team is deleted. |
| `season_odds` | id, league_id → leagues, team_id → teams, week, playoffs, title, bye, expected_wins, seeds (JSONB), games (JSONB), result, out_round, reason, computed_at | [Playoff odds](Playoff-Odds.md), one row per team per week (unique team_id, week), so there is a history. Chances are 0 to 1 and may be empty. `result`: champion, knocked or missed. `out_round`: the playoff round lost in. `reason`: why there are no odds. Rows go when the league or team is deleted. Migration `c5d18f7a2b93` |

## NFL data (shared by everyone)
| Table | Key fields | Notes |
|---|---|---|
| `players` | id, gsis_id, sleeper_id, espn_id, yahoo_id, name, position, nfl_team, status, injury_status, depth_chart_order, gameday_status (with its season, week and time), return_date, news_checked_at | One row per player, linking every platform's id. `gameday_status` is kept apart so the daily sync can't undo an inactive ([ADR-074](../Decisions/ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md)); `return_date` is ESPN's ([ADR-089](../Decisions/ADR-089-P4-Return-Dates-Only-Extend.md)) |
| `nfl_games` | id, game_id, season, week, game_type, home, away, kickoff_at, home_score, away_score, spread_line, total_line, roof | Kickoff drives the freeze rule; betting lines refreshed by the daily nflverse ingest |
| `live_games` | espn_id, season, week, state, period, clock, scores, possession, remaining_fraction | Game-day state from the ESPN scoreboard (P2) |
| `player_week_stats` | gsis_id, season, week, season_type, opponent, stats (JSONB), offense_snap_pct | Bulk-loaded from nflverse, idempotent per week ([ADR-030](../Decisions/ADR-030-Stats-In-PostgreSQL.md)) |
| `player_week_usage`, `team_week_usage` | gsis_id or team, season, week, red-zone and end-zone targets, red-zone carries, team red-zone drives | Counted from play-by-play; the plays themselves are not stored ([ADR-071](../Decisions/ADR-071-P4-Play-By-Play-Counts-Only.md)). Shown on the player sheet, not a model input |
| `depth_chart_weeks` | gsis_id, season, week, depth_tier | Starter, backup and so on, for the model ([ADR-063](../Decisions/ADR-063-P4-Depth-Charts-And-Player-Background-Tables.md)) |
| `player_background` | gsis_id, birth_date, rookie_season, draft_year, draft_round, draft_pick | What the model knows about a rookie before he plays |
| `injury_reports` | gsis_id, season, week, report_status, roster_status, practice_status, injury, played | nflverse weekly injury reports and reserve lists; used for injury-game marking, model features and the fitted chance he plays (`played`, [ADR-068](../Decisions/ADR-068-P4-Questionable-Players-Projected-If-Playing.md)) |
| `player_status_snapshots` | player_id, season, week, captured_at, injury_status, depth_chart_order | A row whenever a player's injury status or depth slot changed at a compute, so the model can learn from what was known then |
| `player_news` | item_id, player_id, published, headline, story, fetched_at | Every note about every projected player, kept for good ([ADR-083](../Decisions/ADR-083-P4-Player-News-For-Every-Player-Archived.md)) |

## Projections
| Table | Key fields | Notes |
|---|---|---|
| `projections` | id, player_id, season, week, **scoring_key**, points, p10, p50, p90, factors (JSONB), **model_version**, p_play, expected, training_id, source, computed_at, **frozen** | `scoring_key` = hash of scoring rules, so leagues with identical scoring share rows. Never overwritten after the player's kickoff. `p_play`: the chance he plays; `expected`: points weighted by it; `source`: `live`, or `backtest` for a week the app missed ([ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)) |
| `model_trainings` | id, method_version, trained_at, data_season, data_week, status, holdout, gate, files | Every trained model, stored in the database; `gate` says why it went live or not ([ADR-073](../Decisions/ADR-073-P4-Model-Trainings-In-The-Database.md), [ADR-076](../Decisions/ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md)) |
| `ros_projections` | player_id, season, from_week, scoring_key, horizon_key, points, games, weekly, model_version | Rest-of-season value for waivers and trades (P2) |
| `projection_grades` | projection_id, actual_points, genuine (computed_at < kickoff_at) | Feeds the accuracy page |

## Operations
| Table | Key fields | Notes |
|---|---|---|
| `sync_runs` | id, job_id, kind, league_id?, requested_by, status, started_at, finished_at, result, error | Every job run: shown as "updated N min ago", polled by the web app, and used for debugging |

## Later phases
P5 (names not final) `chat_conversations`, `chat_messages`, a searchable copy of `player_news` (pgvector embeddings), `ai_usage` (daily counts) · P7 Yahoo OAuth tokens on `platform_accounts`, encrypted like the ESPN cookies · P8 `push_subscriptions`, `alerts` ([ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md)).

Related: [Multi-Tenancy](../Concepts/Multi-Tenancy.md) · [Architecture](Architecture.md) · [Projection Model](Projection-Model.md)
