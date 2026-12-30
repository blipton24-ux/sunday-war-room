---
title: "ADR-120: Three rings at the top of Home"
date: 2026-12-17
tags: [adr, design, p6, home]
status: accepted
---
# ADR-120: Three rings at the top of Home

> Amended 2026-12-28 by [ADR-168](ADR-168-P5-Strategy-Phase-And-P6-Closed.md): the playoff simulation is P5 part 1, Playoff odds.

> Amended 2026-12-28 by [ADR-178](ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md): the third gauge shows playoff odds in the regular season and title odds once the playoffs start.

> Amended 2026-12-29 by [ADR-179](ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md): the third gauge shows the odds with the record beneath, labelled Playoff odds, then Title odds (built 2026-12-29).

## Context
The owner liked the three rings at the top of the WHOOP app (sleep, recovery, strain): one glance tells you how you stand. The owner asked for something similar on Home, for how good the team is and its playoff chances.

## Options considered
| Option | Rings, on the same example (Week 9) | Upside | Downside |
|---|---|---|---|
| **A** | Lineup 94% (of the best possible projected points), Strength 2nd of 12 (rest-of-season roster value), Playoffs 68% | Is it set, how good is it, will I make it | Playoffs needs a season simulation and future matchups |
| **B** | Lineup, Strength, Health 88% (points from players likely to play) | All cheap, ships with Home | No playoff number |
| **C** | No rings yet | Least work | Loses the at-a-glance summary |

This week's win chance is left out of every option: the score strip already shows it on every screen.

## Decision
Option A: Lineup, Strength and Playoffs. Lineup and Strength ship with Home. Playoffs is its own build step (simulating the rest of the season from the projections, which needs every future week's matchups stored); until it lands, that ring shows the record and standing.

## Why
- The three rings answer three different questions, none repeated elsewhere.
- Playoff chances is the number the owner asked for.
- The owner's call (2026-12-17).

## Trade-offs accepted
Home ships before the Playoffs ring is real; the simulation adds work beyond the screen.

Related: [Home screen spec](../Specs/Home-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
