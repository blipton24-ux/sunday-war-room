---
title: "ADR-098: One player sheet for every player tap"
date: 2026-12-17
tags: [adr, design, ui, p6]
status: accepted
---
# ADR-098: One player sheet for every player tap

## Context
Tapping a player expanded the row on Lineup only; the backlog wanted points over the last starter on a Player screen (U-20), and no screen said what a player tap does elsewhere. The shared player row is built in P6 step 1, so the answer was needed then.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Full Player page | From Waivers, tap Jaylen Warren: a new page opens; back returns | Room for everything | Loses your place when comparing |
| **Player sheet** | On Lineup, tap Warren: a sheet slides up with his range, reasons, news and value; swipe down and the lineup is still there | Keeps context; Apple's own pattern for details | A tall sheet needs care at small heights |
| No Player screen | Rows expand in place; U-20 stays on Waivers and Trades | Nothing new | Player info differs screen by screen |

## Decision
Tapping any player anywhere opens one player sheet over the current screen (range, reasons, news, points over the last starter), pulled up to full height and swiped down to return. On desktop it opens as a right-hand panel ([ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)).

## Why
- On a phone people compare players; keeping the screen underneath keeps their place.
- One component instead of a different detail view per screen.

## Trade-offs accepted
Built in P6 step 3 with Lineup ([ADR-127](ADR-127-P6-Player-Sheet-Built-With-Lineup.md), 2026-12-17); step 9 adds it to the other screens, and U-20 lands there.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md) · [Decisions index](INDEX.md)
