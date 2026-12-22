---
title: "UI Screens"
date: 2026-11-08
tags: [spec, ui, design]
---
# UI Screens

## Purpose
The map of every screen: what it answers, where its spec is, and whether P6 has redone it yet. The look itself (colors, fonts, spacing) is in `DESIGN.md` (repo root) and explained in the [Design System](Design-System.md).

## Users
A fantasy manager on a phone first: Sunday morning, during games, and midweek. Desktop is secondary but complete.

## Behaviour
### On every screen
- **Score strip** on top: both scores, LIVE / PROJ / FINAL and the win chance. Tapping it opens Matchup ([ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md), [ADR-130](../Decisions/ADR-130-P6-Tapping-The-Strip-Opens-Matchup.md)).
- **Phone:** four tabs: Home, Lineup, Matchup, More. More holds Rankings, Waivers, Trades, Accuracy, Settings and the league switcher. Chat joins in P5 ([ADR-097](../Decisions/ADR-097-P6-Chat-Tab-Hidden-Until-P5.md)). Pulling down re-reads the latest saved numbers; Refresh league in More fetches new ones from Sleeper or ESPN.
- **Desktop:** a left sidebar with every football screen; Settings is in the league menu ([ADR-117](../Decisions/ADR-117-P6-Settings-In-League-Menu.md)); the player sheet opens in the right column ([ADR-104](../Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)).
- **Tapping a player** on Lineup, Matchup, Waivers or Rankings opens the [player sheet](Player-Sheet.md).
- **Loading, empty, error, stale and offline** look the same everywhere ([ADR-099](../Decisions/ADR-099-P6-Shared-Screen-States.md), [ADR-115](../Decisions/ADR-115-P6-Shared-Parts-And-States.md)).
- **An ESPN league whose sign-in expired** shows "Reconnect ESPN" instead of its data.

### The screens
| Screen | Answers | Spec | P6 state (2026-12-21) |
|---|---|---|---|
| Home | Do I need to do anything? | [Home](Home-Screen.md) | Merged |
| Lineup | Who should I start this week? | [Lineup](Lineup-Screen.md) | Merged |
| Matchup | Am I winning, and who is doing it? | [Matchup](Matchup-Screen.md) | Merged |
| Waivers | Who should I pick up, and who do I let go? | [Waivers](Waivers-Screen.md) | Merged |
| Rankings | How good is he compared with everyone in my league? | [Rankings](Rankings-Screen.md) | Merged |
| Player sheet | What do I need to know about this player? | [Player sheet](Player-Sheet.md) | Merged |
| Accuracy | Can I trust these numbers? | [Accuracy](Accuracy-Screen.md) | Built on `p6-accuracy`: four posters, lineup calls first (ADR-160) |
| Trades | Is this trade good for me? | None yet; below | Old layout, deferred |
| Settings | My leagues, platforms, theme and account | None yet; below | Old layout |
| Sign in, Onboarding | Get in and connect a league | None yet; below | Old layout |

### Screens P6 has not redone yet
They already have the new colors, fonts and shell from step 1; their layouts date from P1-P3.

**Trades (P2):** the league's trade rules in the title (this-season value only for dynasty and keeper leagues, trade deadline). "Ideas for you" with a slider for how much the other team may lose (0-3 points a week, default 1), each idea showing what I give and get and both teams' change a week, with "Open in the analyzer". The analyzer: pick any two teams and the players each gives; the result shows each team's change a week, best lineup before and after, and who has to be dropped ([ADR-048](../Decisions/ADR-048-Trades-Lineup-Impact.md)).

**Accuracy (P6):** four posters: the lineup-call record, the best call, the projections against a simple guess (each player's average), and by position; past-season results before week 1 ([Accuracy screen](Accuracy-Screen.md)).

**Settings:** connected platforms, leagues, theme (match my phone, light, dark), install, sign out, delete account; for the app's owner, a model preview switch that shows only while a model runs in shadow ([ADR-081](../Decisions/ADR-081-P4-Going-Live-In-Shadow-Mode.md)).

**Sign in:** the logo, "Sign in with Google" and "Email me a link".

**Onboarding:** choose a platform, then **Sleeper** (a username) or **ESPN** (a pasted league link; a private league adds a guided copy-and-paste of two cookies, with a "finish on a computer" screen and an emailed link on phones, [ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md)); pick your team in each league (ESPN's own team preselected); syncing progress; Home.

## Design
- **Tokens:** `DESIGN.md`. A test fails if the web app's colors drift from it (`web/src/lib/design-tokens.test.ts`).
- **Pictures:** screenshots of each redone screen are in its spec.
- **Accessibility:** WCAG 2.1 AA in both themes, checked on every screen by the end-to-end tests ([ADR-041](../Decisions/ADR-041-Accessibility-Standard.md)); tap targets of at least 44 px.
- **History:** the P1-P4 look (dark navy, parchment and bronze, called Sunday War Room) is in [ADR-032](../Decisions/ADR-032-Visual-Sunday-War-Room-Style.md) and `mockups/p1-screens-v3.html`. P6 replaced it.

## Edge cases
- No league yet: every league screen sends the user to onboarding.
- Several leagues: Home covers them all; the other screens show the one picked in the league switcher.
- 390 px and 360 px phones, and 320 px (200% text zoom): no sideways scroll, checked in the end-to-end tests.

## Status
2026-12-21: updated as each screen ships; the order of the remaining screens is in the [P6 Build Plan](../Build-Plan/P6-Build-Plan.md).

Related: [Design System](Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Features by Phase](Features-by-Phase.md) · [ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md) · [PWA](../Concepts/PWA.md) · [Specs index](INDEX.md)
