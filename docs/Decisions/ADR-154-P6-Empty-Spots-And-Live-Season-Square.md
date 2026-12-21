---
title: "ADR-154: Empty starting spots are shown, and this week's season square goes live"
date: 2026-12-21
tags: [adr, p6, ui, lineup, matchup]
status: accepted
---
# ADR-154: Empty starting spots are shown, and this week's season square goes live

## Context
A platform leaves an empty starting spot out of the starters it sends. Lineup hid the gap, and Matchup pulled every later player up a row, so a tight end could sit opposite a flex. On the player sheet, this week's square kept showing the projection after his game had started ([ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md)).

## Options considered
- List only the players who are started, as before.
- **Show every starting slot, with a note where nobody is started** (chosen by the owner).

## Decision
- **Empty spots:** Lineup and Matchup send the league's starting slots in order (`slots`), and the screens draw one row per slot. A spot with nobody in it reads "Nobody in this spot" with a dashed circle. Benches of different sizes still leave a blank space.
- **Order:** QB, RB, WR, TE, every kind of flex, DST, K. Which slots there are, and how many of each, comes from the league's own settings (three flexes give three flex rows). The same on Lineup and Matchup, for every platform.
- **Season grid, this week:** once his game starts, the square shows his points so far, then his score, in his team's color like any played week. It keeps its outline, and is labelled with its week number ("Wk 15") instead of "Now". The totals under the grid count finished, published games only.
- **Season grid, best week:** the ring around his best week is gone; the darkest shade still marks his biggest games.
- **An open sheet** refreshes every 45 seconds while his game is on, like Lineup and Matchup.

## Why
Owner requests while using the app (2026-12-21).

## Trade-offs accepted
- A live square's shade can change as he scores, because shades are a share of his best week.

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [Matchup screen](../Specs/Matchup-Screen.md) · [Player sheet](../Specs/Player-Sheet.md) · [Decisions index](INDEX.md)
