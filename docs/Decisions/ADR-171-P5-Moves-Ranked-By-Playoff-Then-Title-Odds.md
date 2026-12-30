---
title: "ADR-171: Moves are ranked by playoff odds, then by title odds"
date: 2026-12-28
tags: [adr, product, strategy, p5]
status: accepted
---
# ADR-171: Moves are ranked by playoff odds, then by title odds

> Amended 2026-12-28 by [ADR-178](ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md): the switch at about 75% applies to moves only. Home shows playoff odds all regular season and title odds once the playoffs start. The line for moves, and what happens below it, is settled when Trades is shaped.

## Context
Trades and pickups were ranked by points a week added to the best lineup ([ADR-047](ADR-047-Waivers-Value-Added.md), [ADR-048](ADR-048-Trades-Lineup-Impact.md)). Strategy needs a goal: getting in and winning it all can favour different moves.

## Options considered
On the same example: a team at 55% to make the playoffs can trade for steady points now, or for a player with a better weeks 15-17.

| Option | What is ranked first | Upside | Downside |
|---|---|---|---|
| A. Always playoff odds | The steady points | Protects the season | A safe team is told nothing useful about winning it |
| B. Always title odds | The weeks 15-17 player | Aims at the championship | Can cost a team its playoff place |
| **C. Switch** | Steady points at 55%; weeks 15-17 once fairly safe | Right goal at each stage | Needs a threshold, and the switch must be explained |

## Decision
Option C, chosen by the owner on 2026-12-28.
- Moves are ranked by **playoff odds** until the team is fairly safe, then by **title odds**.
- "Fairly safe" is **about 75%**, a starting point to test on past seasons, not a settled number.
- Both numbers are always shown.
- The app says when it switches.
- The user can override.

Not built: it needs the season simulation (P5 part 1).

## Why
Getting in comes first; once that is fairly safe, winning it matters more.

## Trade-offs accepted
Two goals are harder to explain than one, and the order of the list can change when the team crosses the line.

## Open questions
The threshold, after replaying past seasons.

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-047](ADR-047-Waivers-Value-Added.md) · [ADR-048](ADR-048-Trades-Lineup-Impact.md) · [ADR-168](ADR-168-P5-Strategy-Phase-And-P6-Closed.md) · [Decisions index](INDEX.md)
