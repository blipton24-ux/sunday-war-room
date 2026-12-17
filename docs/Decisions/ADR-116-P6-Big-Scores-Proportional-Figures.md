---
title: "ADR-116: Big scores use proportional figures"
date: 2026-12-17
tags: [adr, design, p6]
status: accepted
---
# ADR-116: Big scores use proportional figures

## Context
DESIGN.md asked for tabular (fixed-width) figures in every score. In Schibsted Grotesk that gives the decimal point a full digit's width, so the large scoreboard number on Home and Lineup reads "106 . 3" (backlog U-22, seen in the step 1 build screenshots).

## Options considered
| Option | What happens, on the same example (the Week 9 scoreboard, 106.3 to 62.0) | Upside | Downside |
|---|---|---|---|
| **A** | The two big scoreboard numbers use proportional figures and read "106.3"; lists, tables, the score strip and rings keep tabular figures | Tight, natural big score; columns still line up | The big number's width can shift a little as digits change live |
| **B** | Tabular figures everywhere, as written | One rule, no exceptions | The big score keeps the gap around the point |

## Decision
Option A. The big scoreboard score (`stat` at 2.6rem and up, in `web/src/components/matchup.tsx`) uses proportional figures; every other number stays tabular. DESIGN.md says so.

## Why
- Tabular figures exist so digits line up in columns; a single big score has no column to line up with.
- The owner's call (2026-12-17).

## Trade-offs accepted
During live scoring the big number can change width by a few pixels; it sits alone on its side of the card, so nothing next to it moves.

Related: [Design System](../Specs/Design-System.md) · [ADR-109](ADR-109-P6-Fonts-Schibsted-Grotesk-And-Source-Sans-3.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
