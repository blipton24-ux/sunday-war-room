---
title: "ADR-099: Five shared screen states"
date: 2026-12-17
tags: [adr, design, ui, p6]
status: accepted
---
# ADR-099: Five shared screen states

## Context
The plan named loading, empty and error states without saying what they look like; left open, each screen would invent its own spinner and "No data".

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Five shared patterns** | Week 15 Waivers, nothing helps: "No pickup beats your lineup this week. See rest of season"; ESPN down: "Couldn't reach ESPN. Showing 10:42 scores. Retry" | Every screen feels finished and alike; game-day failures still show data | Five patterns to design and test |
| Simple everywhere | A spinner, then a plain message | Quick | Reads as unfinished |
| Per screen | Each loop invents its own | Flexible | Screens drift apart |

## Decision
Every screen uses five shared patterns: **loading**, grey shapes laid out like the content (no spinners); **empty**, one sentence on why and one action; **error**, what failed and Retry, keeping the last data on screen; **stale or syncing**, a quiet "as of 10:42" line; **partial**, each section loads on its own.

## Why
- Empty and error states are part of the design, not leftovers.
- On game day an old score beats a blank screen.

## Trade-offs accepted
Each screen loop still writes its own empty-state copy.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-100](ADR-100-P6-Offline-Keeps-Data-While-Open.md) · [Decisions index](INDEX.md)
