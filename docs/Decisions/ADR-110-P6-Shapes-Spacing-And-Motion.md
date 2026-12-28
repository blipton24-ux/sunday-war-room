---
title: "ADR-110: Shapes, spacing and motion"
date: 2026-12-17
tags: [adr, design, p6]
status: accepted
---
# ADR-110: Shapes, spacing and motion

> Amended 2026-12-28 by [ADR-172](ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md): glass is allowed on the floating tab bar and Ask only; everything else stays flat.

## Context
The wristband idea (a printed play card read at a glance) needed concrete shapes, density and motion rules so every screen loop builds the same way.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Small corners, compact, minimal motion** | Week 15 Lineup: 6 px buttons, 10 px call card, 4 px tags, 52-60 px rows, the verdict words settling in once | Dense and calm; fits more on a phone | Less playful |
| Large rounded, roomy, animated | Pill buttons, 16 px cards, motion on every element | Friendly | Looks generic; less fits; motion distracts on game day |

## Decision
Corners: 4 px tags, 6 px buttons and inputs, 10 px the call card and scoreboard, 16 px the sheet's top, round only for avatars; no pill buttons. Spacing on a 4 px base, compact, taps at least 44 px. Motion minimal: one authored moment (verdict words settle in, 150 ms), the sheet in 300 ms, everything off under reduce-motion; LIVE is a static tag.

## Why
- Matches the matte play-card feel.
- Motion only where it explains a change.

## Trade-offs accepted
Each screen loop applies these through the shared components.

Related: `DESIGN.md` (repo root) · [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-105](ADR-105-P6-Accessibility-Basics.md) · [Decisions index](INDEX.md)
