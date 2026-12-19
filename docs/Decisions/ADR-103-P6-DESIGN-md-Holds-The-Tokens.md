---
title: "ADR-103: DESIGN.md holds the design tokens"
date: 2026-12-17
tags: [adr, design, p6, docs]
status: accepted
---
# ADR-103: DESIGN.md holds the design tokens

## Context
P6 starts a new design system. The design tools (`/design-consultation`, `/design-review`, `/design-shotgun`) read a `DESIGN.md` at the repo root; the vault is the source of truth for decisions.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **DESIGN.md plus the vault** | `/design-review` on Week 15 Lineup checks the page against `FFCC/DESIGN.md` on its own | Tools work with no extra steps; one file of exact values | Two places to keep in step |
| Vault only | All values in the Design System spec; each tool pointed there | One place | Tools may miss it |

## Decision
`FFCC/DESIGN.md` holds the exact values (colors, fonts, spacing, radii); the [Design System spec](../Specs/Design-System.md) holds the reasons and links to it. The web app's Tailwind tokens match `DESIGN.md`, checked by a test.

## Why
- The design tools read DESIGN.md by convention.
- Decisions and reasons stay in the vault.

## Trade-offs accepted
A token change touches DESIGN.md and the web tokens together.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-094](ADR-094-One-Loop-Process-And-Note-Templates.md) · [Decisions index](INDEX.md)
