---
title: "ADR-149: Every score and projection on Matchup is bold"
date: 2026-12-20
tags: [adr, p6, ui, matchup]
status: accepted
---
# ADR-149: Every score and projection on Matchup is bold

## Context
Matchup's head-to-head rows put the higher number in each row in bold and the lower one muted ([ADR-131](ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md)), and showed projections in light grey regular weight ([ADR-134](ADR-134-P6-Matchup-Design.md)). Around the league did the same with each game's scores. On the running screen the mix of weights and greys read as cluttered, and the scoreboard at the top already says who is ahead.

## Options considered
**The same example:** a QB row before kickoff, J. Love 18.2 projected against G. Smith 15.9; a WR row live, J. Chase 8.2 against G. Wilson 11.4.

| Option | What the rows show | Upside | Downside |
|---|---|---|---|
| A. Leader bold, other muted (ADR-131) | 18.2 bold, 15.9 grey; 11.4 bold, 8.2 grey | Each row's leader stands out | Weights change row to row; looks busy |
| **B. All numbers bold** | 18.2, 15.9, 8.2 and 11.4 all bold, finished scores still Volt | One even look; cleaner | Who leads a row is read from the numbers, not the weight |

## Decision
Owner, 2026-12-20: **B**. Every score and projection on Matchup is bold `text` (finished scores stay Volt, [ADR-145](ADR-145-P6-Polish-After-The-First-Screens.md)), in the head-to-head rows, Benches and Around the league. The kickoff time and game clock under a number stay small and muted. The row-leader helper (`rowLeader`) is removed.

## Why
The owner wanted the screen to look cleaner, and which side of a row leads does not need its own styling: the numbers say it, and the scoreboard shows the overall leader.

## Trade-offs accepted
A projection now has the same weight as points scored; the kickoff time under it ("4:25 pm") is what marks it as not yet played. Around the league's team names still put the leading team in bold.

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-131](ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md) · [ADR-134](ADR-134-P6-Matchup-Design.md) · [Decisions index](INDEX.md)
