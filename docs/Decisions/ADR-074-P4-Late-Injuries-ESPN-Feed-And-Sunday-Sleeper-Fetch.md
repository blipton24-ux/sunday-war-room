---
title: "ADR-074: Late injuries: ESPN's injury feed near each kickoff, and Sunday's Sleeper fetch after inactives"
date: 2026-11-20
tags: [adr, model, injuries, data-source, live, p4]
status: accepted
---
# ADR-074: Late injuries: ESPN's injury feed near each kickoff, and Sunday's Sleeper fetch after inactives

## Context
Injury status comes from Sleeper's player list, fetched once a day at 09:15 UTC (`sync_players_job`); Sleeper asks for at most one full-list fetch a day. Teams name inactives 90 minutes before kickoff, and projections freeze at kickoff, so a player ruled out on Sunday morning is frozen as if he plays (backlog M-10; the earlier project traced about 0.26 of a 0.45-point gap to ESPN to this).

Checked 2026-11-20: ESPN's public per-team injuries feed (`sports.core.api.espn.com/v2/sports/football/leagues/nfl/teams/{id}/injuries`) answers without sign-in and links each listed player's current entry, about 150-200 small requests for a full check. The ESPN league adapter (P3) receives `injuryStatus` for rostered players, but only for ESPN leagues.

## Options considered
**The same example:** Puka Nacua is Questionable; at 11:30 Eastern on Sunday the Rams list him inactive.

| | A: ESPN feed on game days | B: Sunday's Sleeper fetch after inactives | **C: both** |
|---|---|---|---|
| How | poll the teams kicking off within about two hours, every 15 minutes | move Sunday's one daily fetch to about 11:45 Eastern | A for every window, B as a safety net |
| 1 PM games | covered | covered | covered |
| Late, Thursday and Monday games | covered | not covered | covered |
| If ESPN changes its feed | late inactives missed | n/a | 1 PM games still covered |

## Decision
**Option C** (owner, 2026-11-20).
- On game days the worker polls ESPN's injury feed for teams kicking off within about two hours, every 15 minutes, and recomputes projections for players whose status changed, before the kickoff freeze. Each status change is recorded in `player_status_snapshots`, like Sleeper's.
- Sunday's Sleeper player-list fetch moves to about 11:45 Eastern (still once a day); other days keep the morning fetch.
- When the two sources disagree, the newer report wins; a failed ESPN poll changes nothing and is logged.
- Whether ESPN shows inactives in time is checked on a real Sunday (Verification Gaps).

## Why
Every kickoff window is covered, and the busiest one stays covered without ESPN. Polling only teams about to play keeps requests low exactly when they matter.

## Trade-offs accepted
A second undocumented ESPN endpoint (beside the scoreboard, [ADR-045](ADR-045-Live-Delivery-Polling.md), and the news feed, [ADR-069](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md)), which may change without notice; a few thousand small requests on a Sunday.

## Result
Built 2026-12-01 (P4 step 10d). Checked first on ESPN's real feed (Chargers, 2026-11-30): a team's list holds each player's **latest** entry, long-resolved ones included; `status` carries the game designation and the inactives ("Mesidor (ankle) is inactive for Sunday's game", posted 71 minutes before kickoff; two more at 75 and 80), while `details.fantasyStatus` still said Questionable for them, so `status` is read and `fantasyStatus` is not. **Owner's rule (2026-11-30): only game-day entries count**, posted within 12 hours before that game's kickoff and not after it (`late_injuries.counts_for_game`, written by the owner): a Monday "Out, in concussion protocol" is about that day, not Sunday, and must not zero a player all week; midweek, the official report and practice status decide. A game-day status is stored apart (`Player.gameday_*`, one game only), so the daily player-list sync cannot undo an inactive; projections and status snapshots read `effective_status` (rest of season keeps the regular status). `app/sources/espn_injuries.py` opens only entries for tracked players not seen before (the link carries both ids); `late_injury_job` runs every 15 minutes and is quiet unless a game is within two hours; changed players are recomputed in every followed league that projects them, both model versions. The Sleeper player list moves to 11:45 Eastern on Sundays (`players_fetch_due`, daylight saving read from the Eastern clock). Reading the live feed works (23 tracked Chargers, 16 entries parsed); the poll on a real Sunday is Verification Gap V-47.

Related: [ADR-068](ADR-068-P4-Questionable-Players-Projected-If-Playing.md) · [ADR-069](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md) · [ADR-045](ADR-045-Live-Delivery-Polling.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
