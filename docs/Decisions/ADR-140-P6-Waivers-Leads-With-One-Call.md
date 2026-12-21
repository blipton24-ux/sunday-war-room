---
title: "ADR-140: Waivers leads with one call"
date: 2026-12-18
tags: [adr, design, p6, waivers]
status: accepted
---
# ADR-140: Waivers leads with one call

## Context
The P2 Waivers screen is a ranked list where every free agent gets the same row, under a Rest of season / This week switch and a rules card. Most weeks a manager makes one or two adds, and Home and Lineup already lead with a single call, so the P6 Waivers step had to choose what the top of the screen shows.

## Options considered
| Option | Top of the screen, on the same example (Week 10, Fixture League) | Upside | Downside |
|---|---|---|---|
| **A** | One card: "Add Jaydon Blue, drop X, bid $26-44, +9.3 pts/wk", then the list | The usual answer at a glance; matches Home and Lineup | One more part to build |
| **B** | The P2 ranked list, cleaned up | Least work | The best move looks like every other row |
| **C** | Sections by position (RB, WR, ...) | Good when hunting one position | The single best move is buried |

The switch: keep it with Rest of season first (A), show both numbers on each row with no switch (B), or Rest of season only (C).

## Decision
Option A: the best lineup move as one card at the top, the other lineup adds below it. The Rest of season / This week switch stays, Rest of season first.

## Why
- Most weeks the answer is one add; the card says it before any scrolling.
- Home and Lineup lead the same way, so the app reads as one product.
- The switch keeps one-week streaming (kickers, defenses, bye fill-ins) without crowding each row with two numbers.
- The owner's call (2026-12-18).

## Trade-offs accepted
A position-by-position view is not offered; the position shows on each row.

## Amended (2026-12-19)
The switch now opens on This Week, and reads "Rest of Season" / "This Week"; each list shows at most 3 rows ([ADR-145](ADR-145-P6-Polish-After-The-First-Screens.md)).

Related: [Waivers screen spec](../Specs/Waivers-Screen.md) · [ADR-047](ADR-047-Waivers-Value-Added.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
