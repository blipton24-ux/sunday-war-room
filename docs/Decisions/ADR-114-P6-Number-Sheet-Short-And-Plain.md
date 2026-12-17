---
title: "ADR-114: "What this number means" sheet: short and plain"
date: 2026-12-17
tags: [adr, design, p6, copy]
status: accepted
---
# ADR-114: "What this number means" sheet: short and plain

## Context
Every projection needs one short explanation of the projection, its range, the reasons and "frozen at kickoff" (backlog U-05), reachable by tapping the number. Two tones were drafted on the same example, Shakir's 11.6.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Short and plain** | "Range 6.0 to 17.9: 8 times in 10, he lands in this range" | Fast to scan mid-decision | Less warm |
| Conversational | "Most weeks like this end between 6.0 and 17.9…" | Friendlier | Longer; slower to scan |

## Decision
The sheet uses **short labelled lines**: title "<points> points: what it means", then Projection ("Our best guess for his points this week."), Range ("8 times in 10, he lands in this range."), Why ("The arrows show what moved it from his usual."), and Frozen at kickoff ("Once his game starts, the projection stops changing so you can compare it with what happened.").

## Why
- The owner's pick; matches "fast, sure calls".

## Trade-offs accepted
The range line must match the range the model ships (80% today, [ADR-092](ADR-092-P4-Ranges-Per-Projection-Band.md)); if the coverage changes, the copy changes with it. Closes U-05.

Related: [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [ADR-098](ADR-098-P6-Player-Sheet.md) · [Decisions index](INDEX.md)
