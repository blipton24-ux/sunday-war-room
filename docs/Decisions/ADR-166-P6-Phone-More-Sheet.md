---
title: "ADR-166: The phone's More menu is a grouped sheet"
date: 2026-12-24
tags: [adr, p6, design, navigation]
status: accepted
---
# ADR-166: The phone's More menu is a grouped sheet

> Amended 2026-12-28 by [ADR-169](ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md): trades, waivers and the move builder are to sit together as Moves in More (not built).

## Context
The owner found the phone's More menu confusing: one list mixed screens, leagues and Refresh, 10 choices with three leagues. It also had to hold up with many leagues. Mockups: `mockups/p6-more.html`, `p6-more-final.html` and `p6-more-r2.html`.

## Options considered
**The same example:** a manager with 15 leagues on a phone wants to switch to one of them, then open Waivers.

**Round 1: where the menu's contents live**

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| 1. A league button in the score strip (**recommended**) | Switches from the top of any screen; More keeps only the five screens | More holds one kind of thing | A second control at the top of the screen |
| **2. A grouped bottom sheet** | More opens a sheet: the current league and Refresh, four big screens, then Settings | Everything stays behind one tab, in groups | The sheet has to hold the leagues too |
| 3. No More button | Players and You tabs replace it; leagues are under You | No catch-all menu | Changes the tab bar |

The owner picked 2 (2026-12-24), against the recommendation of 1. A refined version with the leagues side by side (`p6-more-final.html`) was rejected because it does not scale to many leagues; the owner liked both the list and the big-button formats.

**Round 2: how to switch among many leagues**

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| A. A separate league page (**recommended**, with big buttons) | The league row slides to a list of all 15 | One place for every league | A second page even for a recent league |
| **B. Opens in place** | Three recent leagues appear above the league row, then "All leagues" | A recent league is picked without leaving the sheet | The 15th takes one more step |
| C. A sideways line of recent leagues | Recent leagues are always on the sheet | One tap nearer | Scrolls sideways |

## Decision
The owner picked B with big buttons (2026-12-24), against the recommendation of A.

- More opens a sheet. A card shows the current league with its sync time and **Refresh**.
- Tapping the league opens up to three recently used leagues above it, then **All leagues**, a list with search.
- Under the card, big buttons: Rankings, Waivers, Trades, Accuracy, then Settings across the width. **Connect a league** is last.
- **The owner's rule:** changing league closes only the league list. The sheet stays open, because you may want to go somewhere else next.
- The tabs stay Home, Lineup, Matchup, More; Chat still joins in P5 ([ADR-097](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md)). The desktop league menu only loses Sign out ([ADR-163](ADR-163-P6-Sign-Out-Only-In-Settings.md)).

Measured taps, counting opening More: **3** to a recent league; **4** to the 15th, plus a scroll or a search.

This amends [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) (the phone's More menu), [ADR-115](ADR-115-P6-Shared-Parts-And-States.md) (the phone's league switcher) and [ADR-163](ADR-163-P6-Sign-Out-Only-In-Settings.md) (Refresh moves into the league card).

## Why
- Screens, leagues and Refresh are separate groups instead of one list.
- The list of leagues grows without crowding the sheet.

## Trade-offs accepted
- A league that is not recent takes one more tap than a recent one, plus a scroll or search.
- Closing More after a switch is a separate tap.

## Implementation choices
Not owner decisions: the recently used order is remembered on the device. As drawn in the mockup, the search box shows with more than 8 leagues and "All leagues" with more than 4.

## Open questions
Swiping and the keyboard over league search are untried on a real phone (V-75). The mockup draws no "ESPN disconnected" league ([ADR-164](ADR-164-P6-ESPN-Disconnected-State.md)).

Related: [UI Screens](../Specs/UI-Screens.md) · [Settings screen](../Specs/Settings-Screen.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-163](ADR-163-P6-Sign-Out-Only-In-Settings.md) · [Decisions index](INDEX.md)
