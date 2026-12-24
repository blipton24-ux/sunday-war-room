---
title: "ADR-167: Settings on desktop: Appearance moves to the left column"
date: 2026-12-24
tags: [adr, p6, design, settings]
status: accepted
---
# ADR-167: Settings on desktop: Appearance moves to the left column

## Context
[ADR-165](ADR-165-P6-Settings-Look-Docked-Panel.md) put Leagues and Connections on the left and the selected league, Appearance, the app card and Account on the right. After using the working preview on 2026-12-24, the owner found the right column much longer than the left.

## Options considered
**The same example:** a manager opens Settings on a desktop with a league shown on the right.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Move the theme picker only (the main agent's suggestion) | Theme sits under Connections; the app card stays on the right | One small move | Splits the Appearance section across the two columns |
| **Move the whole Appearance section** | Theme, then the app card, sit under Connections; the right has the league and Account | Columns closer in length; the section stays together | The left column is no longer only leagues and logins |
| Move Account instead | Sign out and Delete account sit under Connections | Shortens the right column too | Would change the phone order, or split it from the desktop order |

## Decision
On desktop the Appearance section moves to the left column. Left: Leagues, Connections, Appearance (the theme picker, then the app/install card). Right: the selected league or ESPN panel, Model preview when present, Account. The phone order does not change.

The owner first asked for one thing to move; the main agent suggested the theme picker; the owner then asked for the install card to move too (2026-12-24).

## Why
- The two columns are closer to the same length.
- The phone order stays as it is, and matches reading the desktop left column and then Account.

## Trade-offs accepted
The approved mockup `mockups/p6-settings-r3.html` still shows the old columns; this ADR and the [Settings screen spec](../Specs/Settings-Screen.md) are what to follow.

## Result
2026-12-24: built on branch `p6-settings`, reviewed and tested (870 API, 295 web unit and 156 browser tests passed, 1 skipped). Not shipped or merged.

Related: [ADR-165](ADR-165-P6-Settings-Look-Docked-Panel.md) · [ADR-161](ADR-161-P6-Settings-One-Page-Leagues-First.md) · [Settings screen](../Specs/Settings-Screen.md) · [Decisions index](INDEX.md)
