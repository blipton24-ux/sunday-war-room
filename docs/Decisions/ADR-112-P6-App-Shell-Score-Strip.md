---
title: "ADR-112: App shell: a slim score strip on every screen"
date: 2026-12-17
tags: [adr, design, layout, p6]
status: accepted
---
# ADR-112: App shell: a slim score strip on every screen

> Amended 2026-12-24 by [ADR-163](ADR-163-P6-Sign-Out-Only-In-Settings.md): Sign out leaves the phone's More menu and lives in Settings only.

> Amended 2026-12-24 by [ADR-166](ADR-166-P6-Phone-More-Sheet.md): the phone's More menu is a sheet with the current league and Refresh, a recent-leagues switcher and big screen buttons.

> Amended 2026-12-28 by [ADR-172](ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md): the phone's bottom tabs become a floating glass pill.

## Context
Step 1d needed the frame every screen is built in: what sits at the top, where the league and week live, and where "the call" goes. Four directions were built on the same Week 15 Lineup, phone and desktop (`mockups/p6-shell-four-directions.html`): a scoreboard strip (V1), a call bar docked above the tabs (V2), a big title with no header (V3) and a graphite band (V4). The owner liked V1's desktop strip and V2's call bar, but V2 only works if the app can make the swap. A check on 2026-12-17 found Sleeper's API is read-only and ESPN's write endpoint is unofficial, so the swap can't be made for users (backlog P-31).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **V1 with a simple strip** | Sunday 2:41 pm: the top shows logo, You 88.4, Gridiron Gurus 74.1, LIVE, 71% and a Volt win bar; Tuesday it shows 121.6 to 108.3 with a PROJ tag | Where you stand is always one glance away; same shape all week | Takes about 50 px on every screen |
| V2 call bar | "Start Shakir, sit Coker" docked above the tabs with Swap | Action in thumb reach | Needs a swap the app can't make on Sleeper |
| V3 big title | Large "Lineup" with league and week in small text | Calm, most room | Weak week control and brand |
| V4 graphite band | Dark band and tabs even in light mode | Most branded | Heavy; most to build |

## Decision
Every screen uses **V1 with a simple score strip** (`mockups/p6-shell.html`):
- **Phone:** under the status bar, one strip: logo tile, "You" and the opponent's score (each with a small label above), LIVE when games are on or PROJ otherwise, the win chance, and a thin Volt win bar. Below it, the page title with the week switcher on its right (‹ Week 15 ›) and the league name in the line under the title. Bottom tabs Home, Lineup, Matchup, More ([ADR-097](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md)); the league switcher is in More.
- **Desktop:** the sidebar holds the logo, navigation and league ([ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)); the same strip spans the top of the main area, then the main column and the right column.
- **The call card** stays in the content with "Swap it in Sleeper ↗" (opens the user's league on the platform), since the app does not change lineups.
- Shown at true iPhone size (390 × 844 points), light and dark (`screenshots/p6-shell-light.png`, `p6-shell-dark.png`).

## Why
- The owner's pick: the desktop strip read well, and the phone now matches it.
- The swap stays with the platform: the app remains read-only, as Sleeper requires.

## Trade-offs accepted
This amends [ADR-096](ADR-096-P6-Slim-Phone-Header.md): the phone's top now holds the score instead of the league and week, which move under the page title. Before a league has a matchup (preseason, a bye week of the fantasy schedule), the strip shows the team's projected total alone; that state is designed with the shared states.

Related: [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-096](ADR-096-P6-Slim-Phone-Header.md) · [ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md) · [Decisions index](INDEX.md)
