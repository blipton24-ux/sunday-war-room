---
title: "ADR-109: Fonts: Schibsted Grotesk and Source Sans 3"
date: 2026-12-17
tags: [adr, design, p6, typography]
status: accepted
---
# ADR-109: Fonts: Schibsted Grotesk and Source Sans 3

## Context
The new brand needed its own type: a display voice for the call and scores, and a text face with even-width numbers. Fonts must be free for a public app; two Fontshare candidates (Cabinet Grotesk, Satoshi) had unclear licensing for redistribution, so they were dropped.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Schibsted Grotesk + Source Sans 3** | "Start Shakir, sit Coker" in upright Schibsted Grotesk 800; projections like 11.6 in Source Sans 3 with tabular numbers | Both OFL on Google Fonts; calm and decisive; numbers line up | Neither is a household name |
| Archivo (today) | As the current app | Already loaded | Part of the old look the owner chose to replace |
| A monospace face for all numbers | Scores like a terminal | Digits always align | Wider, fewer columns on a phone; looks technical |

## Decision
Schibsted Grotesk (weights 800 and 900) for titles, scores, the call and the verdict words; Source Sans 3 for body, labels, buttons and numbers with `tabular-nums`. Loaded with `next/font/google`, self-hosted at build.

## Why
- Upright, wide-ish type reads as a decision, not the condensed italic broadcast style competitors use.
- Tabular numbers keep live scores from jumping.

## Trade-offs accepted
Archivo is removed when the theme is built (step 1d).

Related: `DESIGN.md` (repo root) · [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-032](ADR-032-Visual-Sunday-War-Room-Style.md) · [Decisions index](INDEX.md)
