---
title: "ADR-102: Cards only for things you act on"
date: 2026-12-17
tags: [adr, design, ui, p6]
status: accepted
---
# ADR-102: Cards only for things you act on

## Context
Nearly every section of every screen sat in its own rounded card (score header, alerts, lineup check, starters, bench). Stacked cards read as a generic, assembled app and spend padding a phone can't spare.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Cards earn it** | Week 15 Lineup: the swap suggestion is a card; starters run as a plain list under a heading; about two more players fit on screen | Calmer, denser, more distinctive | Each screen needs real section structure |
| Cards everywhere | Every section boxed, as today | Familiar | Generic; less fits |
| Per screen | Decided in each loop | Flexible | Inconsistent |

## Decision
A card is used only for something you act on or that stands alone (the matchup scoreboard, a suggested swap, a trade idea). Lists (starters, bench, waivers, rankings) are plain rows under section headings.

## Why
- A card should mean "this is one thing".
- More rows on screen means less scrolling on a phone.

## Trade-offs accepted
Each screen loop applies the rule; replaces "cards separate from the page by surface level" in [ADR-032](ADR-032-Visual-Sunday-War-Room-Style.md).

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-032](ADR-032-Visual-Sunday-War-Room-Style.md) · [Decisions index](INDEX.md)
