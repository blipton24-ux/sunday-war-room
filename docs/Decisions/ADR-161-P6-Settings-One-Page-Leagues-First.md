---
title: "ADR-161: Settings is one page, leagues first"
date: 2026-12-24
tags: [adr, p6, ui, settings]
status: accepted
---
# ADR-161: Settings is one page, leagues first

> Amended 2026-12-24 by [ADR-165](ADR-165-P6-Settings-Look-Docked-Panel.md): one Add leagues row sits under the leagues, and on desktop the page has two columns, with Appearance and Account on the right.

> Amended 2026-12-24 by [ADR-167](ADR-167-P6-Settings-Desktop-Appearance-On-The-Left.md): on desktop, Appearance moves to the left column; Account stays on the right.

## Context
Settings is the last signed-in screen P6 has not redone apart from Trades. It opens with the account and connected platforms and puts leagues third, with sign out and delete at the bottom. The redesign needed an order, and whether it stays one page.

## Options considered
**The same example:** a manager with two leagues who wants to change which team is theirs in one of them.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **A. One page, leagues first** (Leagues, Connections, Appearance and app, Account) | Opens Settings and the leagues are at the top | What changes most is first; delete stays far from everyday controls | A longer page |
| B. A short menu opening smaller pages | Opens Settings, taps "Leagues", then the league | Short screens | An extra tap for very few settings |
| C. One page in the old order (account and connections first) | Scrolls past the account and platforms to reach the league | Familiar | The likeliest change sits below things rarely touched |

## Decision
Option A (owner, 2026-12-24).

## Why
- Leagues are the most likely thing to change.
- There are too few settings to need sub-pages.
- Delete account stays last, away from everyday controls.

## Trade-offs accepted
A longer page than a menu of sub-pages.

Related: [Settings screen](../Specs/Settings-Screen.md) · [ADR-162](ADR-162-P6-Settings-League-Row-And-Panel.md) · [Decisions index](INDEX.md)
