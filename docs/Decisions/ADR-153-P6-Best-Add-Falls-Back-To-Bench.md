---
title: "ADR-153: Desktop polish: bench best add, Matchup fits, live sheet, even Rankings rows"
date: 2026-12-20
tags: [adr, p6, ui, waivers, matchup]
status: accepted
---
# ADR-153: Desktop polish: bench best add, Matchup fits, live sheet, even Rankings rows

## Context
Waivers led with a "Best add" card only when an add improved the starting lineup ([ADR-140](ADR-140-P6-Waivers-Leads-With-One-Call.md)). When none did, the screen showed no card, even when a free agent was a clear bench upgrade ([ADR-141](ADR-141-P6-Waivers-Bench-Upgrades.md)). On Matchup on a computer, the starters did not fit under the big scoreboard, so the user had to scroll to see his whole lineup.

## Options considered
- Keep the card for lineup adds only.
- **Fall back to the best bench upgrade when no add improves the lineup** (chosen; the owner: "it doesn't always have to improve your lineup, it can also upgrade your bench").

## Decision
- **Waivers:** the Best add is the best lineup add. If there is none, it is the best bench upgrade, labelled "Best add, upgrades your bench" and showing who he replaces and that player's points. This works on This Week and Rest of Season.
- **Matchup on a computer:**
  - The two teams sit side by side in the scoreboard, and box-score rows are a little shorter (still 44 px or more to tap).
  - The whole lineup fits on a typical laptop screen.
  - The scoreboard stays put and the two columns scroll on their own.
- **Desktop player panel:** the team card runs to the panel's top edge, so it lines up with the card beside it (Lineup, Rankings, Waivers, Matchup). On Matchup the panel is 420 px like the other screens while a player is open, so his card isn't cut; the league list keeps 340 px.
- **Player sheet mid-game:** the big number is his points so far (labelled "so far, projected N"), then his score once the game is final. The sheet reads this from its own fetch, so it works when opened from Rankings or Waivers, not just Lineup and Matchup. Free agents have no live source and keep their projection.
- **Rankings rows:** every row is the same size; the taller number-one row from [ADR-151](ADR-151-P6-Rankings-Design.md) is dropped. The picked row looks like Lineup's: a bar on its left edge and a light tint, instead of an outline.

## Why
Owner requests while using the app on a computer (2026-12-20).

## Trade-offs accepted
- A bench upgrade in the lead card can look like a must-do when it is only depth.

Related: [Waivers screen](../Specs/Waivers-Screen.md) · [Matchup screen](../Specs/Matchup-Screen.md) · [Decisions index](INDEX.md)
