---
title: "ADR-151: Rankings design: pinned controls, tier headers, Volt edge on your players"
date: 2026-12-20
tags: [adr, p6, ui, design, rankings]
status: accepted
---
# ADR-151: Rankings design: pinned controls, tier headers, Volt edge on your players

> Amended 2026-12-20 by [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md): a tier is a 10-point value band, not a drop of 5.

## Context
Rankings is a reference list ([ADR-146](ADR-146-P6-Rankings-Is-A-Reference-List.md)) with an owner filter ([ADR-147](ADR-147-P6-Rankings-Owner-Filter.md)) and search ([ADR-148](ADR-148-P6-Rankings-Search.md)). Four mockup rounds explored the row, the controls and ways to show tiers; a "staircase" of tiers did not read well.

## Options considered
- No tiers: a plain ranked list.
- Tiers as a staircase of indented blocks (round 3): rejected by the owner, it did not work well.
- **Tiers as section headers that pin under the controls** ("Tier 1", a hairline to the edge), the next header pushing the last one away (chosen, T1).

## Decision
- The title, the Rest of season / This week switch, the search box, the owner switch, the position chips and the column labels stay pinned under the score strip; only the players scroll. A soft shadow appears under them once the list moves.
- Rest of season is shown in tiers: a new tier starts where the 0-100 value drops 5 or more from the player above (replaced 2026-12-20 by 10-point bands, [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md)). Tiers come from the whole league list, so a filtered view keeps each player's real tier. This week has no tiers.
- Each row: league-wide rank with a position tag carrying his position rank ("RB 2"), photo, name, team chip and owner (with an injury tag), and the value with points a week over the last starter under it (desktop: Value, Over, A week columns). The number one row is taller (dropped in [ADR-153](ADR-153-P6-Best-Add-Falls-Back-To-Bench.md): all rows the same size).
- Your players get a 4 px Volt edge, with a thin olive line beside it in light so it holds 3:1.
- Team chips never shrink or cut off; the owner's name gives way instead.
- Search shows "N matches for …. Ranks stay league-wide."; an empty result says what to do with one button (Clear search, Clear filters).
- Tapping a row opens the player sheet ([ADR-150](ADR-150-P6-Player-Sheet-Design.md)); on desktop it sits in the right column, opening on the top player.
- Rows settle in when a filter changes; off under reduced motion.

## Why
The owner wanted a clean, put-together list that is pleasing to look at, with the filters fixed while scrolling and position ranks easy to read. Headers that pin show where tiers break without moving rows around.

## Trade-offs accepted
- The position tag holds a number, against DESIGN.md's "numbers in labelled columns": the owner asked for clearer position ranks.
- The Volt edge is a new use of Volt, the "ours" signal.
- Team chips stay at their DESIGN.md size (0.62rem), not the mockup's 0.7rem, to match every other screen.
- The tier rule (a drop of 5) is fixed, not tuned per league.

Related: [Rankings screen](../Specs/Rankings-Screen.md) · [ADR-091](ADR-091-P4-Rankings-Value-On-An-S-Curve.md) · [ADR-146](ADR-146-P6-Rankings-Is-A-Reference-List.md) · [Decisions index](INDEX.md)
