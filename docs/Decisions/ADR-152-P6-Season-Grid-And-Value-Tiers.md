---
title: "ADR-152: One 18-week season grid on the sheet; Rankings tiers as 10-point value bands"
date: 2026-12-20
tags: [adr, p6, ui, design, player-sheet, rankings]
status: accepted
---
# ADR-152: One 18-week season grid on the sheet; Rankings tiers as 10-point value bands

## Context
After using the built screens on a real league, the owner asked for three changes:
- The sheet showed This season (played weeks only) and Coming up (four weeks) as two sections, so the grid changed shape every week.
- Rankings tiers used "a new tier where the value drops 5 or more" ([ADR-151](ADR-151-P6-Rankings-Design.md)). On the real league the values ran 100, 97, 86, 83, 83, 83, 82, 80, 79… and never dropped 5 again, so nearly everyone was Tier 2.
- The Why list showed an arrow tile on the left and the strength arrows (↑↑) on the right.

## Options considered
Tier rule (asked 2026-12-20):
- **10-point value bands** (chosen): Tier 1 is 90-100, Tier 2 is 80-89, down to Tier 10.
- Natural breaks: cut at the biggest gaps into about 8 tiers; sizes vary week to week.
- 12 per tier, like draft rounds.

## Decision
- **Season grid:** the sheet shows one Season section of 18 squares, 3 rows of 6, every NFL regular-season week.
  - Played weeks show the opponent and his points in his team's color (darker for a bigger game, best week ringed; ring dropped in [ADR-154](ADR-154-P6-Empty-Spots-And-Live-Season-Square.md)).
  - This week and later show the opponent and his projection, tinted Easy, Fair or Tough with the word. This week is outlined (it read "Now" until [ADR-154](ADR-154-P6-Empty-Spots-And-Live-Season-Square.md); now its week number, like the rest).
  - A bye says Bye, a missed game says Out. Weeks before his first game or not loaded yet stay empty.
  - The separate Coming up section is gone, and the API returns every remaining week through 18.
- **Tiers:** 10-point value bands, so a value always means the same tier in every league and every week.
- **Why:** only the arrow tile on the left. The right-side strength arrows are removed.
- **Rankings desktop:** the column says Weekly (was A week).

## Why
The grid keeps the same shape all season. Value bands are easy to read ("Tier 2 is worth 80-something") and always split the list. The single left arrow is cleaner.

## Trade-offs accepted
- The sheet no longer shows a reason's strength (↑ against ↑↑), only its direction.
- Weeks after the fantasy season (for example week 18) may show the opponent and matchup without a projection.
- Bands can make one big tier when many players share a range, and an empty band has no header.

Related: [Player sheet](../Specs/Player-Sheet.md) · [Rankings screen](../Specs/Rankings-Screen.md) · [ADR-150](ADR-150-P6-Player-Sheet-Design.md) · [ADR-151](ADR-151-P6-Rankings-Design.md) · [Decisions index](INDEX.md)
