---
title: "ADR-133: Matchup live lines: what it comes down to, and what is left out"
date: 2026-12-17
tags: [adr, matchup, p6]
status: accepted
---
# ADR-133: Matchup live lines: what it comes down to, and what is left out

## Context
During the games Matchup showed the scores and the win chance, but the most nervous moment of a week, one game left to decide it, still needed the user's own subtraction. Lineup had also passed its Top performers shelf to Matchup (ADR-123), and the screen had a two-sentence note for when the game clocks are estimated from kickoff (`clock_source: kickoff_estimate`).

## Options considered
| Question | Options, on the same example (Monday 9 pm: you 118.4, Riverside 126.0; you have Kelce left, they have nobody) | Chosen |
|---|---|---|
| The deciding game | **A** a line in the grown strip, "Kelce needs 7.7 to win"; **B** nothing, the score and win chance tell it | A |
| Players left | **A** "5 left" under each score; **B** nothing, the rows show live, Final or kickoff | B |
| Big days | **A** nothing, the rows show who scores; **B** one line of top scorers; **C** the poster shelf | A |
| Clocks down | **A** the shared muted banner once; **B** "est." on every clock; **C** nothing | A |

## Decision
- **What it comes down to**: when at most two starters are left to play across both teams, the grown strip shows one line under the split bar: "Kelce needs 7.7 to win" (only the user's player left), "Pacheco needs 7.7 to beat you" (only theirs), "Kelce vs Pacheco: you need 4.1 more than him" (one each), "Kelce and Rice need 7.7 together" (two on one side), and once settled, "Kelce did it: up 2.3". The number is the points gap on the live scores and updates with them. One helper builds the wording, with a unit test per case.
- **No players-left count** and **no big-days part**: the rows already tell both. The `TopPerformers` poster shelf leaves the app.
- **Clocks down**: the shared muted banner (ADR-115) once above the rows: "Game clocks are down: time left is estimated. Scores are live."

## Why
- The owner's calls (2026-12-17): one line for the one question of Monday night; everything else that would repeat the rows is cut.

## Trade-offs accepted
The "needs" wording has several cases (both sides, two on one side, ties); limiting it to two players left keeps it simple. Above two players left there is no line.

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-129](ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md) · [ADR-123](ADR-123-P6-Lineup-Leads-With-The-Call.md) · [ADR-115](ADR-115-P6-Shared-Parts-And-States.md) · [Decisions index](INDEX.md)
