---
title: "ADR-096: Slim phone header"
date: 2026-12-17
tags: [adr, design, ui, p6]
status: accepted
---
# ADR-096: Slim phone header

> Amended 2026-12-17 by [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md): the phone's top holds a slim score strip; the league and week move under the page title.

## Context
At 360 px the phone header held five controls in one row (logo, league menu, week stepper, refresh, theme toggle), above every screen, with no order of importance. Found in the P6 design review of the [P6 Build Plan](../Build-Plan/P6-Build-Plan.md).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Slim header** | Week 15 on a phone: the bar reads "Dynasty Bros · Week 15 ‹ ›", with "synced 3m ago" under the league name | Least chrome; pull-to-refresh is a habit people already have | Refresh is less visible; theme moves a tap deeper |
| Keep all five | The same five controls, restyled | Nothing moves | Crowded at 360 px |
| Two rows | Logo and league on top; "‹ Week 15 ›" moves into each page title | Roomy | Two places to look; taller chrome |

## Decision
Slim header. On phones the header holds the league name (with "synced 3m ago" under it) and the week stepper only. Refresh is pull-down-to-refresh; the theme setting moves to Settings.

## Why
- Every element in the header shows on every screen, so each one has to earn its place.
- Pull-to-refresh is the phone convention.

## Trade-offs accepted
Refresh is no longer a visible button; the synced line keeps sync status visible. Desktop layout is [ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md).

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [ADR-101](ADR-101-P6-Theme-Follows-The-Phone.md) · [Decisions index](INDEX.md)
