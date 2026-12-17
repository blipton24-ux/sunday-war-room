---
title: "ADR-105: Five accessibility basics in the design system"
date: 2026-12-17
tags: [adr, design, ui, p6, accessibility]
status: accepted
---
# ADR-105: Five accessibility basics in the design system

## Context
[ADR-041](ADR-041-Accessibility-Standard.md) enforces contrast and the plan has 44 px taps, but focus, motion, zoom, screen-reader updates and color-only meaning were unwritten, and retrofitting them across eleven screens costs far more than building them into shared parts.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Add all five** | Week 15 Matchup: a keyboard user sees a clear focus ring; a screen reader hears "You lead 88 to 74" without interruption; a Bust range also says "Bust" | Built once into shared parts | Some tests to write |
| Contrast and taps only | As planned | Less work now | Gaps found later, screen by screen |

## Decision
The design system adds: visible focus rings in the palette; live scores announced politely to screen readers; animation off under the phone's reduce-motion setting; layouts that work at 200% text zoom; nothing shown by color alone. Each gets a test where one is possible.

## Why
- Cheap in shared parts, expensive per screen.

## Trade-offs accepted
Real screen-reader checks by hand go in Verification Gaps.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-041](ADR-041-Accessibility-Standard.md) · [Decisions index](INDEX.md)
