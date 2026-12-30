---
title: "ADR-176: The season simulation is written new, using ideas from the earlier project"
date: 2026-12-28
tags: [adr, model, strategy, p5]
status: accepted
---
# ADR-176: The season simulation is written new, using ideas from the earlier project

> Amended 2026-12-28 by [ADR-177](ADR-177-P5-How-The-Season-Simulation-Works.md): the approved plan for part 1 sets a speed goal (under 5 seconds a league), takes the schedule and tiebreakers from each league's platform, and leaves the screen to mockups ([Playoff Odds spec](../Specs/Playoff-Odds.md)).

## Context
Playoff odds (P5 part 1) need a season simulation, and an earlier project already has one. Reusing anything from it needs the owner's approval ([ADR-002](ADR-002-Fresh-Build.md)). [ADR-174](ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md) draws injuries player by player, which affects what can be reused.

## Options considered
On the same example: a star running back misses three weeks in one simulated season.

| Option | What happens | Upside | Downside |
|---|---|---|---|
| A. Copy the earlier simulator and adapt it | It sees only the team's overall strength | Schedule, standings and bracket already work | No injuries, trades or pickups |
| **B. Write it new, player by player, reusing ideas only** | The backup starts, and the score drops by the difference | Injuries by player; a trade is tested by swapping players and running it again | More to build; costs more computing |

## Decision
Option B, chosen by the owner on 2026-12-28. No code is copied. Not built.

Ideas kept from the earlier project:
- playing out the bracket for title odds;
- reading how each remaining game changes the odds off the same draws;
- refusing to run when schedule and team IDs don't match;
- showing whole percentages.

## Why
- A backup steps in when a starter is out, which [ADR-174](ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md) needs.
- A trade can be tested by swapping players and running it again.

## Trade-offs accepted
The schedule, standings and bracket are built again, and player-level draws cost more computing. Speed is to be measured.

## Verification
- Compare with the earlier simulator on the same league, with injuries off.
- Replay past seasons.

## Open questions
Not decided: the speed budget, tiebreakers, where the schedule comes from and the screen.

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-002](ADR-002-Fresh-Build.md) · [ADR-171](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md) · [ADR-174](ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md) · [Decisions index](INDEX.md)
