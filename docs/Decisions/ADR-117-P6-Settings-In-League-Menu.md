---
title: "ADR-117: Settings lives in the league menu on desktop"
date: 2026-12-17
tags: [adr, design, p6, navigation]
status: accepted
---
# ADR-117: Settings lives in the league menu on desktop

> Amended 2026-12-24 by [ADR-163](ADR-163-P6-Sign-Out-Only-In-Settings.md): Sign out leaves the desktop league menu and lives in Settings only.

## Context
The step 1 shell put Settings in the desktop sidebar list after Accuracy, and the league button at the bottom of the sidebar opened a menu with the leagues, "Connect a league", "Refresh league" and "Sign out". The owner asked for Settings in that menu, the way desktop apps such as Claude keep settings behind the account button at the bottom of the sidebar.

## Options considered
| Option | What happens, on the same example (on Lineup, wanting to switch the theme) | Upside | Downside |
|---|---|---|---|
| **A** | Settings in the sidebar list and in the league menu | Found either way | The same item in two places |
| **B** | Settings only in the league menu; the button shows a small gear | The list holds only football screens; matches a familiar desktop pattern | One click more, and a first-time user has to open the menu once |

## Decision
Option B, on desktop. The sidebar list ends at Accuracy; the league menu has Settings above "Refresh league", and the league button carries a gear icon and is shaded while Settings is open. The phone is unchanged: Settings stays in the More menu, which already plays this role.

## Why
- Settings, refresh and sign out are about the account and the app, not this week's team, so they belong together.
- The gear tells a first-time user the button opens more than a league switch.
- The owner's call (2026-12-17).

## Trade-offs accepted
Settings takes two clicks instead of one; it is visited rarely.

Related: [ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md) · [ADR-097](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md) · [Design System](../Specs/Design-System.md) · [Decisions index](INDEX.md)
