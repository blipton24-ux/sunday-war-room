---
title: "ADR-178: Home shows playoff odds until the playoffs; moves turn to title odds"
date: 2026-12-28
tags: [adr, product, strategy, p5]
status: accepted
---
# ADR-178: Home shows playoff odds until the playoffs; moves turn to title odds

## Context
[ADR-171](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md) ranks moves by playoff odds until a team is fairly safe (about 75%), then by title odds. The replay then showed how unsteady that line is: of the practice-league teams that reached 75%, 16% still missed the playoffs and 45% later fell back under it. It also had to be settled which number Home shows.

## Options considered
The options put to the owner, on the same example: a team that reaches 76% in week 7 and is at 72% in week 9.

| Option | What happens | Upside | Downside |
|---|---|---|---|
| Switch once | Turns to title odds in week 7 and stays | Steady | Keeps aiming at the title after safety is gone |
| On at 75%, off below 60% (60% untested) | Still on title odds in week 9 | Little flipping, and it can come back | Two lines to explain |
| Switch exactly at 75% | Back to playoff odds in week 9 | Simple | Can flip back and forth |

The owner picked none of these for Home, and answered by separating Home from moves.

## Decision
The owner, 2026-12-28, in their words:

> Start using title odds for making moves I think but home can still show playoff odds until we are in the playoffs

- **Home** shows **playoff odds** for the whole regular season and **title odds** once the playoffs start. No percentage switches it.
- **Moves** (trades, waivers, move builder) start using **title odds**.

**A reading, not the owner's words:** consistent with ADR-171, moves turn to title odds once the team is fairly safe; before that they are judged by playoff odds.

Home's part was built 2026-12-29; moves are not built.

**On ADR-171's "both numbers are always shown":** the owner's newer words govern Home (playoff odds until the playoffs). Showing both is left to the Strategy screen's design.

## Why
No separate reason was given. It keeps Home's number from changing meaning in the middle of the regular season.

## Trade-offs accepted
In the regular season a safe team's moves can be judged by title odds while Home shows playoff odds.

## Open questions
To be settled when Trades is shaped ([Open Questions](../Specs/Open-Questions.md) #23): the exact line for moves (about 75%), and what happens when a team drops back under it.

Related: [Playoff Odds spec](../Specs/Playoff-Odds.md) · [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-120](ADR-120-P6-Home-Rings.md) · [ADR-171](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md) · [Decisions index](INDEX.md)
