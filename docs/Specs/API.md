---
title: "API (/api/v1 endpoints)"
date: 2026-11-08
tags: [spec, api]
---
# API: the `/api/v1` endpoints

## Purpose
The list of what the web app can ask the server for. `api/openapi.json` is the exact contract, generated from the code; this note explains it.

REST + OpenAPI ([ADR-014](../Decisions/ADR-014-API-REST-OpenAPI.md)). Every endpoint except `/health` requires a valid token. Every league-scoped endpoint checks membership and returns **404** if the user doesn't belong ([Multi-Tenancy](../Concepts/Multi-Tenancy.md)).

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness (no auth) |
| GET | `/api/v1/me` | Current user + memberships |
| DELETE | `/api/v1/me` | Delete account and its data |
| PATCH | `/api/v1/me/preview` | `{on}`: the app owner switches the model preview on or off ([ADR-081](../Decisions/ADR-081-P4-Going-Live-In-Shadow-Mode.md)). 403 `not_owner` for everyone else |
| POST | `/api/v1/platforms/sleeper/connect` | `{username}` → 202 + `{job_id}`; the worker finds the user's leagues for the season (result on the job) |
| POST | `/api/v1/platforms/espn/probe` | P3 ([ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md)): `{link}` (a league URL or id) → 202 + `{job_id}`; the worker asks ESPN once with no cookies. Job result: `public` (with `leagues`, `teams`), `private`, or `unsupported`. 422 `invalid_league_link` |
| POST | `/api/v1/platforms/espn/credentials` | P3: `{espn_s2, swid}` → 202 + `{job_id}`. Saved **encrypted** ([ADR-052](../Decisions/ADR-052-Credential-Encryption.md)); only the account id is queued. Job result: `leagues` (each with `team_id`, ESPN's id for the user's own team). 422 `invalid_cookies`. The cookies are never returned or echoed |
| DELETE | `/api/v1/platforms/espn` | P3: forget the saved cookies. Followed leagues stay and ask to reconnect |
| GET | `/api/v1/leagues` | Leagues the user follows (`needs_reconnect`: this user's own platform login was refused) |
| POST | `/api/v1/leagues` | Follow a league `{platform, external_id}` → 202, enqueues `sync_league`. Only leagues offered by the user's latest connect (Sleeper username, ESPN link or ESPN cookies) can be followed; a league offered by an ESPN cookie connect is then read with that user's cookies |
| GET | `/api/v1/leagues/{id}/teams` | Teams in the league (for choosing "my team"); each has the platform's own `external_id` and `owner_external_id` so onboarding can preselect the user's team |
| PATCH | `/api/v1/leagues/{id}` | Set `my_team_id` |
| DELETE | `/api/v1/leagues/{id}` | Unfollow |
| POST | `/api/v1/leagues/{id}/refresh` | Enqueue sync → returns `{job_id}` (202 Accepted) |
| GET | `/api/v1/jobs/{job_id}` | Job status (queued/running/done/failed) + small `result`; visible to the requester and members of the job's league |
| — | *League data routes (matchup, lineup, waivers, trades)* | P3: return 409 `credentials_expired` when this user's own ESPN cookies were refused, so no one is shown data fetched with a league-mate's login |
| GET | `/api/v1/leagues/{id}/matchup?week=&team_id=` | Head-to-head: both sides' starters and benches, projections, ranges, win probability, scores. While games are live: each player's points so far, game clock, has-the-ball, share of the game left; `live`, `clock_source` (scoreboard / kickoff estimate), `scores_updated_at`. `team_id` opens any other matchup in the league ([ADR-132](../Decisions/ADR-132-P6-Matchup-Around-The-League.md)). 409 `team_not_chosen` until my team is set |
| GET | `/api/v1/leagues/{id}/scoreboard?week=` | Every matchup of the week with scores and win chances: "Around the league" ([ADR-132](../Decisions/ADR-132-P6-Matchup-Around-The-League.md)) |
| GET | `/api/v1/leagues/{id}/lineup?week=` | My lineup: current vs best, swaps worth at least 0.5 points ([ADR-126](../Decisions/ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md)) and the slot moves they need, plans for Questionable starters, live points |
| GET | `/api/v1/players/{id}/projection?league_id=&week=` | The player sheet: the projection with its range and reasons, plus his `season` (every week with points or matchup difficulty, bye, rank at his position, usage), scored with the league's rules ([ADR-150](../Decisions/ADR-150-P6-Player-Sheet-Design.md), [ADR-152](../Decisions/ADR-152-P6-Season-Grid-And-Value-Tiers.md)). Membership of `league_id` is checked (404) |
| GET | `/api/v1/home` | P6: Home across every league the user follows: gauges, swaps, questionable players, the best waiver add and trade idea (1+ pt/week), this week's news, last week's recap, and why a league shows nothing (ADR-122) |
| GET | `/api/v1/leagues/{id}/accuracy` | The Accuracy posters: lineup calls (record, points, every call, saved or replayed), the latest week and games left, the projections against a simple guess (weeks won, % closer, by position), the share inside the range, and which weeks were worked out afterwards; null parts before they exist ([ADR-160](../Decisions/ADR-160-P6-Accuracy-Poster-Wall.md), [spec](Accuracy-Screen.md)) |
| GET | `/api/v1/leagues/{id}/trades/rosters` | P2: every team's roster with rest-of-season points per week, league kind and trade deadline |
| POST | `/api/v1/leagues/{id}/trades/evaluate` | P2: `{team_a_id, team_b_id, a_gives, b_gives}` → each team's best-lineup points per week before/after, drops needed, lineups ([ADR-048](../Decisions/ADR-048-Trades-Lineup-Impact.md)). 422 `invalid_trade` |
| GET | `/api/v1/leagues/{id}/trades/suggestions?max_loss=` | P2: trades that help my lineup most while the other team loses at most `max_loss` pts/week (0–3). Cached per sync |
| GET | `/api/v1/leagues/{id}/waivers?horizon=ros\|week` | P2, P6: free agents in two lists, each row tagged `section` (lineup adds worth 0.5+ a week, bench upgrades worth 1+ a week, ADR-141, ADR-144): points added, suggested drop and its points, waiver status, FAAB bid guide ([ADR-047](../Decisions/ADR-047-Waivers-Value-Added.md)). 409 `team_not_chosen` until my team is set |
| GET | `/api/v1/leagues/{id}/rankings?horizon=ros\|week` | P4 step 13d: every projected player in the league, ranked (rest of season by points per week over the last starter, [ADR-077](../Decisions/ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md); this week by projection), with his rank at his position and his fantasy team ([ADR-090](../Decisions/ADR-090-P4-Rankings-Screen.md)). 409 `team_not_chosen` until my team is set |

## Conventions
- JSON, snake_case on the wire; the generated TS client exposes the same names.
- Errors: `{ "detail": "...", "code": "..." }` with proper HTTP status codes.
- Long work never happens in a request: it's **202 + job id**.
- Data responses include `as_of` (last sync time) so the UI can show freshness, and `model_version`.
- Projections may carry `p_play` (the chance he plays) and `expected` (points weighted by it) for a player who may sit ([ADR-068](../Decisions/ADR-068-P4-Questionable-Players-Projected-If-Playing.md)).
- Player rows carry `game_status` (upcoming / in_progress / final / bye); players whose game started are locked in lineup suggestions. `actual_points` is filled from nflverse once a game is final.
- Screens list `unsupported_rules`: league scoring rules that aren't scored yet (shown, never hidden).
- Rate limiting per user on refresh endpoints (and the P5 chat): one manual refresh per league per minute; a refresh while a sync is already queued returns that job instead of starting another.

Related: [OpenAPI and the typed client](../Concepts/OpenAPI-Typed-Client.md) · [REST vs GraphQL](../Concepts/REST-vs-GraphQL.md) · [Data Model](Data-Model.md) · [UI Screens](UI-Screens.md)
