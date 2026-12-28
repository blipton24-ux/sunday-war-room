---
title: "ADR-095: The UI/UX overhaul (P6) comes before the AI assistant (P5)"
date: 2026-12-17
tags: [adr, phasing, ui]
status: accepted
---
# ADR-095: The UI/UX overhaul (P6) comes before the AI assistant (P5)

> Amended 2026-12-28 by [ADR-168](ADR-168-P5-Strategy-Phase-And-P6-Closed.md): P6 is closed. Sign in and Onboarding moved to P8; Trades, the playoff simulation and chat readiness moved to P5.

## Context
With P4 merged (2026-12-17), the next phase in order was P5, the AI assistant and strategy tendencies ([ADR-049](ADR-049-Phases-Reordered-ESPN-First.md)). The screens, though, had grown one feature at a time since P1 (waivers, trades, live game day, ESPN, rankings, accuracy) without a design pass, and the owner judged the UI the weakest part of the app. A store app later (wrapping the web app with Capacitor, after deploy) also depends on screens that already work well on phones.

## Options considered
| Option | What happens next | Upside | Downside |
|---|---|---|---|
| **P6 next, then P5** | Every screen, button and the theme reworked now; the Chat tab and tendency badges are built into the new design | New features land in a finished design system instead of being restyled later | The assistant waits one phase |
| P5 next, as planned | The assistant built on the current screens, then everything restyled in P6 | Keeps the published order | The Chat tab and badges get designed twice |

## Decision
P6 (UI/UX overhaul) runs next, then P5. The phase names keep their numbers, so links and backlog rows stay valid; only the order changes. The overhaul is designed phone-first (bottom tabs, tap targets of at least 44 px, room for the notch and home bar, nothing that needs hover), so a store app later needs no redesign. Each screen goes through [the loop](../Process.md), starting with its spec.

## Why
- The current screens are the most visible weakness; P5's screens can then use the new design from the start.
- Phone-first design is required for a later store app and costs nothing extra now.

## Trade-offs accepted
P5 moves back by one phase. The P6 scope (which screens, in what order) is decided in the P6 plan, step by step.

Related: [ADR-049](ADR-049-Phases-Reordered-ESPN-First.md) · [ADR-050](ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md) · [ADR-032](ADR-032-Visual-Sunday-War-Room-Style.md) · [ADR-094](ADR-094-One-Loop-Process-And-Note-Templates.md) · [Features by Phase](../Specs/Features-by-Phase.md) · [Decisions index](INDEX.md)
