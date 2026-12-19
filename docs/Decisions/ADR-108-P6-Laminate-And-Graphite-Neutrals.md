---
title: "ADR-108: Laminate and graphite neutrals, status colors with words"
date: 2026-12-17
tags: [adr, design, p6]
status: accepted
---
# ADR-108: Laminate and graphite neutrals, status colors with words

## Context
With the theme following the phone ([ADR-101](ADR-101-P6-Theme-Follows-The-Phone.md)), both themes need their own neutrals, and START, SIT and CLOSE need colors that never depend on color alone ([ADR-105](ADR-105-P6-Accessibility-Basics.md)).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Laminate and graphite** | Week 15 Lineup in daylight: cool grey `#EEF0EA` ground, white rows; at night: graphite `#101210`, never navy | Reads in sun; away from the navy every competitor uses | Light and dark both need design care |
| Navy dark with a parchment light (today) | As the current app | Familiar | Looks like Sleeper and theScore |

## Decision
Light: ground `#EEF0EA`, surface `#FFFFFF`, raised `#F6F7F3`, line `#D8DCD3`, text `#12140F`, muted `#5B6157`. Dark: `#101210`, `#1B1E1A`, `#252923`, `#33382F`, text `#EEF1EA`, muted `#9AA196`. Status: START `#0B7A3E` / `#4CD486`, SIT `#C2261B` / `#FF7A6B`, CLOSE `#A15C00` / `#F2B445`, always with the word.

## Why
- Every pairing passes WCAG AA in both themes (checked 2026-12-17).
- Neutral grounds let Volt be the only loud color.

## Trade-offs accepted
Position colors are kept from the old palette as small slot tags only.

Related: `DESIGN.md` (repo root) · [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-101](ADR-101-P6-Theme-Follows-The-Phone.md) · [ADR-041](ADR-041-Accessibility-Standard.md) · [Decisions index](INDEX.md)
