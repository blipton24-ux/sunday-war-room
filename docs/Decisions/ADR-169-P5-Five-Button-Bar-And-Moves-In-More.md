---
title: "ADR-169: The bar is Home, Lineup, Matchup, Strategy, More; Moves sits in More"
date: 2026-12-28
tags: [adr, design, navigation, p5]
status: accepted
---
# ADR-169: The bar is Home, Lineup, Matchup, Strategy, More; Moves sits in More

> Amended 2026-12-28 by [ADR-172](ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md): the bar floats as a glass pill; it ships first with today's four buttons, and Strategy appears when its screen works.

## Context
P5 ([ADR-168](ADR-168-P5-Strategy-Phase-And-P6-Closed.md)) adds odds, a path to the playoffs, trades, season-long waivers and a move builder. The phone bar had four buttons (Home, Lineup, Matchup, More), with Waivers and Trades inside More.

## Options considered
| Option | Where "trade my WR for two RBs" is found | Upside | Downside |
|---|---|---|---|
| A. Moves and Strategy both on the bar, no More | Moves on the bar | One tap to trades | The league switcher and Settings need a new home |
| B. One big Strategy tab | Inside Strategy, with season-long waivers | One place for season decisions | One screen holds very different jobs |
| C. Home as a coach, everything else under Tools | A card on Home, or Tools | Advice comes to the user | Browsing goes through Tools |

## Decision
The owner took option A, **changed so that Moves sits in More** (decided 2026-12-28):

| Place | Holds |
|---|---|
| Bar | Home, Lineup, Matchup, **Strategy**, More |
| Strategy | Odds, path to the playoffs, stress test, luck meter, odds story, season recap |
| Moves, inside More | Trades, waivers, move builder |

The Strategy button appears only once its screen exists. Not built yet.

## Why
- The league switcher and Settings stay where they are, in More.
- Season odds get a place of their own on the bar.

## Trade-offs accepted
Moves is two taps when browsing.

## Open questions
- Proposed, not decided: advice on Home or Strategy opens the right spot in Moves directly; Rankings becomes Moves' full player list.
- The desktop sidebar ([ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)) with these names is for the screen's own Shape.

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) · [ADR-166](ADR-166-P6-Phone-More-Sheet.md) · [ADR-170](ADR-170-P5-Ask-Button-On-Every-Screen.md) · [Decisions index](INDEX.md)
