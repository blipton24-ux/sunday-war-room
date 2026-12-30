---
title: "ADR-174: Playoff odds use average injury rates by position"
date: 2026-12-28
tags: [adr, model, strategy, p5]
status: accepted
---
# ADR-174: Playoff odds use average injury rates by position

## Context
Playoff odds are to consider future injuries ([P5 Build Plan](../Build-Plan/P5-Build-Plan.md)), and the code has no chance of one. How the season simulation treats injuries that have not happened yet had to be settled before part 1 is shaped. In the data, regulars miss 11.5 to 14.6% of their remaining games.

## Options considered
On the same example, with made-up numbers: a team with three stars and no bench.

| Option | What the simulation does | That team's odds | Upside | Downside |
|---|---|---|---|---|
| A. Ignore future injuries | Everyone healthy today stays healthy | 80% | Nothing to build | Too confident; depth counts for nothing |
| **B. Average rates by position** | Players randomly miss games in each simulated season | 72% (a deep team barely moves) | Rewards depth; rests on measured numbers | A fragile and a durable player get the same risk |
| C. Each player's own risk | Rates from his age and injury history | Not worked out | Tells players apart | Untested whether past injuries predict new ones |

## Decision
Option B, chosen by the owner on 2026-12-28. Not built.

Measured on the app's own data, 2013-2025, on regulars in two straight games; a miss is a game with no offensive snap:

| Position | Chance to miss the next game | Share of remaining games missed | Average absence (games) | Never back that season |
|---|---|---|---|---|
| QB | 4.5% | 14.6% | 4.2 | 24% |
| RB | 4.4% | 13.4% | 3.9 | 20% |
| WR | 4.4% | 11.5% | 2.8 | 11% |
| TE | 6.2% | 14.5% | 2.6 | 9% |

Known injuries and return dates are separate and stay as they are now.

## Why
- It rewards depth.
- It rests on measured numbers.
- C can be added later if a test shows it helps.

## Trade-offs accepted
- The rates include some benchings, so they are to be refined when building.
- A fragile player and a durable one get the same risk.

## Verification
Replay past seasons and compare predicted with actual playoff rates, with and without future injuries.

## Update 2026-12-28
The rates were measured again while building part 1,: `api/app/model/injury-rates-1.0.0.json`, fitted on the 2013-2023 regular seasons. A miss now counts only if the player is on the injury report or a reserve list that week, so healthy benchings and suspensions are left out. The table above is the figure the decision was made on; the simulation uses these:

| Position | Chance to miss the next game | Average absence if he returns (games) | Never back that season |
|---|---|---|---|
| QB | 4.9% | 2.8 | 29% |
| RB | 5.9% | 2.9 | 18% |
| WR | 5.4% | 2.5 | 17% |
| TE | 6.2% | 2.4 | 22% |

In the replay, modelling future injuries made no measurable difference to accuracy; single odds moved 1.2 points on average, 9.3 at most. The decision is unchanged.

## Open questions
Whether to reuse the earlier project's simulation was decided the same day: written new ([ADR-176](ADR-176-P5-The-Season-Simulation-Is-Written-New.md)). The rest of the simulation is not decided.

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-120](ADR-120-P6-Home-Rings.md) · [ADR-171](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md) · [Decisions index](INDEX.md)
