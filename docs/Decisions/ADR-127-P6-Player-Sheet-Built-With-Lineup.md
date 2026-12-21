---
title: "ADR-127: The player sheet is built with Lineup; on desktop it opens on the call's player"
date: 2026-12-17
tags: [adr, design, p6, lineup]
status: accepted
---
# ADR-127: The player sheet is built with Lineup; on desktop it opens on the call's player

> Updated 2026-12-20: the sheet was redesigned in [ADR-150](ADR-150-P6-Player-Sheet-Design.md) and [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md); the last-5-games chart is gone.

## Context
ADR-098 decided one player sheet for every player tap and said it is built in P6 step 9, while the P6 plan and backlog U-05 put the player sheet and the number sheet in the Lineup loop. On desktop, ADR-104 gives a right-hand column for the sheet, with nothing said about what it shows before a click.

## Options considered
| Choice | Options, on the same example (tap Tre' Harris on Lineup) | Picked |
|---|---|---|
| When to build the sheet | A now, in the Lineup step, with the number sheet; step 9 reuses it; B restyle the in-place expand now, replace it in step 9; C rows not tappable until step 9 | A |
| Desktop right column before a click | A the sheet of the player the call starts (the top starter when set); B the call card pinned there; C an empty "Select a player" prompt | A |

## Decision
The player sheet (range bar, reasons, news, the "what this number means" lines of ADR-114) is built in P6 step 3 and opened from every Lineup row; step 9 adds it to the other screens. On desktop the right column opens on the player the call starts, or the top starter when the lineup is set, and a click on any row switches it. This replaces "Built in P6 step 9" in ADR-098.

## Why
- Lineup is where "why this number?" is asked most; building the row twice is waste.
- The right column then explains the call next to it and is never empty.

## Trade-offs accepted
The Lineup step is about a third larger. U-20 (points over the last starter) still lands with step 9, where waivers and trades use the sheet.

Related: [ADR-098](ADR-098-P6-Player-Sheet.md) · [ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md) · [ADR-114](ADR-114-P6-Number-Sheet-Short-And-Plain.md) · [Lineup screen](../Specs/Lineup-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
