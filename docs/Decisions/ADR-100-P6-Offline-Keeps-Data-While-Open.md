---
title: "ADR-100: Offline: keep data while the app is open"
date: 2026-12-17
tags: [adr, design, ui, p6, pwa]
status: accepted
---
# ADR-100: Offline: keep data while the app is open

## Context
An offline phone shows a plain offline page ([ADR-038](ADR-038-Service-Worker-Scope.md)); backlog U-11 asked whether to keep last-known data. Game day at a stadium or bar is exactly when signal drops.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Save on the phone | Cold open in the stadium shows the 12:05 matchup, marked "as of 12:05", erased at sign-out | Works on a cold open | League data stored on the device; more to build and test |
| Offline page | As today | Nothing new | Useless in the stadium |
| **While open only** | Signal drops at 1:15: the screen keeps 1:15 scores with "as of 1:15"; a cold open offline shows the offline page | Comes almost free with the shared states; nothing stored on the phone | A cold open offline still shows nothing |

## Decision
While the app is open, losing signal keeps the last numbers on screen with the "as of" line ([ADR-099](ADR-099-P6-Shared-Screen-States.md)). Nothing is stored on the phone; ADR-038 is unchanged.

## Why
- Covers the common case (signal drops mid-use) with no device storage.

## Trade-offs accepted
Saving data on the phone (U-11 option B) stays in the backlog for the store app in P8.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-038](ADR-038-Service-Worker-Scope.md) · [ADR-099](ADR-099-P6-Shared-Screen-States.md) · [Decisions index](INDEX.md)
