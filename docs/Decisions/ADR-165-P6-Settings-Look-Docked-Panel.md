---
title: "ADR-165: Settings look: the docked panel, in the app's cards"
date: 2026-12-24
tags: [adr, p6, design, settings]
status: accepted
---
# ADR-165: Settings look: the docked panel, in the app's cards

> Amended 2026-12-24 by [ADR-167](ADR-167-P6-Settings-Desktop-Appearance-On-The-Left.md): on desktop, Appearance (the theme picker and the app card) is in the left column, not the right.

## Context
ADR-161 to ADR-164 settled what Settings holds but not how it looks. Three rounds of clickable mockups were compared on 2026-12-24: `mockups/p6-settings.html`, `p6-settings-r2.html` and `p6-settings-r3.html`.

## Options considered
**The same example:** a manager with three leagues, on a desktop, changes their team in the second one.

| Option (round 1) | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| A. Stacked lists | One column in the middle; the league slides in from the right | Calm and readable | Much of a wide screen stays empty |
| B. Open page | No boxes, two columns; the league slides in from the right | Actions are visible under what they act on | Heavy rules; the league still covers the page |
| **C. Docked panel** | The list stays put and the league is shown beside it, like Lineup; no slide-in | Nothing covers the page | The right side needs something to show at all times |

## Decision
The owner picked C from the three (2026-12-24) and asked for it to be refined, to match the app's design better and to use fewer words in confirm boxes. The owner approved round 2 apart from asking for a better install button and better use of the desktop's right side, then approved round 3.

- **Cards** like the rest of the app, one row per platform under Connections, and a single **Add leagues** row under the leagues (before, each platform had its own).
- **Desktop:** leagues and connections on the left. The right column holds the selected league or platform (the first league until one is picked), then Appearance, the app card and Account.
- **Phone:** one column; a league or ESPN opens in a sheet that slides up.
- **App card:** the logo, "No Huddle app" and a Volt **Install** button ("Show steps" where the browser cannot install). The button is plain while ESPN needs reconnecting, so Reconnect is the one Volt action. On iPhone it opens a sheet with three steps.
- **Confirm boxes**, each with Cancel and one word:

| Title | Line under it | Button |
|---|---|---|
| Disconnect ESPN? | Leagues using this sign-in will pause. | Disconnect |
| Unfollow {league}? | You can add it back anytime. | Unfollow |
| Delete your account? | This can't be undone. | Delete |

## Why
- The owner's picks: the docked panel, the app's own cards, short confirm boxes, and a desktop right side that is used.

## Trade-offs accepted
- The delete box no longer says what is removed.
- The league and account lists sit in cards, which strains two `DESIGN.md` rules ("Don't box lists in cards"; cards only for things you act on, [ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md)). The owner approved the mockup; the rules themselves have not been discussed or changed.

## Open questions
The iPhone steps have not been tried on a real iPhone (V-74).

Related: [Settings screen](../Specs/Settings-Screen.md) · [ADR-161](ADR-161-P6-Settings-One-Page-Leagues-First.md) · [ADR-162](ADR-162-P6-Settings-League-Row-And-Panel.md) · [ADR-166](ADR-166-P6-Phone-More-Sheet.md) · [Decisions index](INDEX.md)
