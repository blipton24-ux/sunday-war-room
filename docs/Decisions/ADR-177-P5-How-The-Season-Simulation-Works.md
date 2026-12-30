---
title: "ADR-177: How the season simulation works"
date: 2026-12-28
tags: [adr, model, strategy, p5]
status: accepted
---
# ADR-177: How the season simulation works

## Context
The simulation is written new, player by player ([ADR-176](ADR-176-P5-The-Season-Simulation-Is-Written-New.md)). Before building it, five choices about what it assumes and shows had to be fixed.

## Options considered
These were put forward as one set of choices in the plan for P5 part 1, each with its reason, for the owner to change any. The same kind of example for each:

| Question | This decision | The other way | Why not the other way |
|---|---|---|---|
| Other managers' lineups | Everyone starts their best lineup | Copy each manager's habit of leaving points on the bench | More to model, before knowing it makes the odds better |
| Future pickups and trades | Nobody makes any | Guess them | Adds noise |
| How odds are shown | "72%", with "over 99%" and "under 1%" | "72.4%" | Looks more exact than it is |
| A league with rules not yet supported | Show the record as today and say why | Show a number anyway | Better no number than a wrong one |
| When odds update | Worked out after each league sync, in the background, and saved | Work them out when Home opens | Home would be slow |

## Decision
The "This decision" column. Approved by the owner on 2026-12-28 as part of the plan, not each picked from options on its own. Built 2026-12-29.

The accuracy replay **may change the best-lineup choice**, if using real lineups makes the odds more accurate.

## Why
Simple, fair to every team, and nothing is shown that the data cannot support.

## Trade-offs accepted
- If a manager really leaves points on the bench, odds come out slightly low. The replay measures how much.
- Early in the season, odds lean a little too much on today's rosters.

How it all fits together: [Playoff Odds spec](../Specs/Playoff-Odds.md).

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-171](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md) · [ADR-174](ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md) · [ADR-176](ADR-176-P5-The-Season-Simulation-Is-Written-New.md) · [Decisions index](INDEX.md)
