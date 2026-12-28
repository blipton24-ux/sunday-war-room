---
title: "ADR-097: Chat tab hidden until P5"
date: 2026-12-17
tags: [adr, design, ui, p6, navigation]
status: accepted
---
# ADR-097: Chat tab hidden until P5

> Amended 2026-12-28 by [ADR-168](ADR-168-P5-Strategy-Phase-And-P6-Closed.md) and [ADR-170](ADR-170-P5-Ask-Button-On-Every-Screen.md): the assistant is P5's last part, and it opens from an Ask button on every screen, not a Chat tab. The bar's new entry is Strategy ([ADR-169](ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md)).

## Context
The bottom bar had Home, Lineup, Matchup, Chat and More, but Chat stays empty until the P5 assistant is built (the code still labelled it P3). One of four main thumb positions led nowhere.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Hide until P5** | Week 15: the bar is Home · Lineup · Matchup · More | Every tap lands somewhere useful | The coming assistant isn't advertised |
| Coming soon screen | Chat opens a placeholder | Shows what's coming | An empty tap every time |
| Rankings until P5 | Rankings takes the slot, then moves back to More | Rankings is one tap away | The bar changes twice |

## Decision
Chat is hidden in P6: the bottom bar is Home · Lineup · Matchup · More. The bar is built so Chat joins as the fourth tab in P5. This amends [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) until P5.

## Why
- A tab that goes nowhere costs trust.
- The space is already planned, so P5 changes no layout.

## Trade-offs accepted
The assistant gets no early placeholder.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [Decisions index](INDEX.md)
