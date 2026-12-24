---
title: "ADR-163: Sign out leaves the league menu and lives in Settings"
date: 2026-12-24
tags: [adr, p6, navigation, settings]
status: accepted
---
# ADR-163: Sign out leaves the league menu and lives in Settings

> Amended 2026-12-24 by [ADR-166](ADR-166-P6-Phone-More-Sheet.md): on the phone, Refresh moves into the More sheet's league card and Connect a league is its last item. The desktop league menu is as decided here.

## Context
The phone's More menu and the desktop league menu both end with Sign out, directly below Refresh league, and it signs out with no confirmation. Settings also has a Sign out button. The Settings redesign asked what belongs in that menu.

## Options considered
**The same example:** a manager on a phone opens More to tap "Refresh league".

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| A. Keep everything | Sign out is right below Refresh league; a slip signs them out at once | One tap to sign out | An easy mistake with no undo step |
| **B. Sign out in Settings only; keep Connect a league and Refresh league** | Refresh league is the last item | No accidental sign out; Connect stays beside the list of leagues | Signing out takes a visit to Settings |
| C. Also move Connect a league to Settings | The menu only switches leagues and refreshes | Shortest menu | People look for Connect where their leagues are listed |

## Decision
Option B (owner, 2026-12-24). Sign out is removed from the More menu and the desktop league menu. This amends [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) (the phone's More menu) and [ADR-117](ADR-117-P6-Settings-In-League-Menu.md) (the desktop league menu).

## Why
- Sign out sat directly below Refresh league with no confirmation.
- It is rarely used.
- People look for Connect a league where their leagues are listed.

## Trade-offs accepted
Sign out takes one step more. With no followed leagues Settings cannot be reached, so neither can Sign out (backlog U-37, left for P6 step 11).

Related: [Settings screen](../Specs/Settings-Screen.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-117](ADR-117-P6-Settings-In-League-Menu.md) · [Decisions index](INDEX.md)
