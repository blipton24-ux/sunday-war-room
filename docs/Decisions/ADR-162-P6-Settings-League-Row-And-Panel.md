---
title: "ADR-162: A league is one row in Settings that opens a panel"
date: 2026-12-24
tags: [adr, p6, ui, settings]
status: accepted
---
# ADR-162: A league is one row in Settings that opens a panel

> Amended 2026-12-24 by [ADR-165](ADR-165-P6-Settings-Look-Docked-Panel.md): on desktop the league is shown in the right column instead of a sheet, and each row also names the platform.

## Context
Each league in Settings is a card with its team picker and Unfollow always showing. With leagues at the top of the page ([ADR-161](ADR-161-P6-Settings-One-Page-Leagues-First.md)), their size decides how far down everything else sits.

## Options considered
**The same example:** a manager with two leagues, on a phone, opening Settings.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| A. Everything visible per league (team picker, Unfollow) | Two cards, each with a picker and an Unfollow button | No extra tap | A long page; Unfollow sits where a stray tap can hit it |
| **B. One row that opens a panel** (name, your team, sync time, ESPN sign-in warning) | Two rows; tapping one slides up a panel with the team picker, Refresh league and Unfollow | Short page; Unfollow is out of the way | One extra tap to change anything |

## Decision
Option B (owner, 2026-12-24). The panel slides up on a phone.

## Why
- The team is usually picked once.
- The page stays short.
- Unfollow is away from stray taps.

## Trade-offs accepted
One extra tap to change a team or refresh from Settings.

## Open questions
None. The desktop form was settled in Design ([ADR-165](ADR-165-P6-Settings-Look-Docked-Panel.md)).

Related: [Settings screen](../Specs/Settings-Screen.md) · [ADR-161](ADR-161-P6-Settings-One-Page-Leagues-First.md) · [ADR-098](ADR-098-P6-Player-Sheet.md) · [Decisions index](INDEX.md)
