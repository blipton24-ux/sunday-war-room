---
title: "ADR-156: The advice record: replayed for past weeks, saved from now on"
date: 2026-12-21
tags: [adr, p6, ui, accuracy]
status: accepted
---
# ADR-156: The advice record: replayed for past weeks, saved from now on

## Context
The app keeps no record of what it suggested, only the final lineup ([ADR-122](ADR-122-P6-Home-Build-Choices.md)). Past advice can be rebuilt from the pre-game projections, the weekly rosters and the actual points: over 2026 weeks 1-15 (one game of week 15 still to play), three teams had 38 such calls, 25 of them right, worth 118.7 points. But a rebuilt record only holds swaps the manager did not make.

## Options considered
**The same example** (made up): the app suggests two swaps; the manager makes the first (+6) and skips the second (+4).

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Replay only | "1 call, 1 right, +4"; the swap that was made is missing | Works for every past week | The better you follow the app, the emptier the record |
| Save from now on | "2 calls, 2 right. You made 1: +6. You skipped 1: +4" | The real answer | Nothing to show for weeks 1-15 |
| **Both** | Saved weeks as above, earlier weeks as a replay, labelled apart | Full today and true over time | Two kinds of record to label |

## Decision
Owner, 2026-12-21: **both**. The app stores its last suggestion before each player's kickoff and grades every one, split into made and skipped; earlier weeks are a replay with the Lineup screen's own rules (best lineup, swaps of 0.5 points or more, [ADR-126](ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md)). The screen shows the season total for the league being viewed, with every call, right and wrong, one tap away. A call counts once both players' games are final.

## Why
Advice that is not saved cannot be recovered, so saving is built first. A list anyone can open makes the total checkable.

## Trade-offs accepted
Advice is saved only while the worker runs (backlog P-27: game days, on a laptop, until P8). The replay's points are what the swaps would have added, not what the manager gained.

## Result
Saving built 2026-12-21, before the screen: `lineup_snapshots` and `api/app/services/lineup_log.py`. A row holds the starters, the calls and who was locked, added after every league sync, game-day injury update and team pick, when something changed. The first version kept one row per call and updated it; review found 12 cases where that lost or misread a call, so rows are now only added and grading reads the history. Not yet seen over a real week (V-70).

Shipping: the owner chose on 2026-12-21 to ship saving and the screen to the running app together. The saving code is already in `main` (PR #12, merged 2026-12-21); the running app gets it when it is next updated. Week 16 starts 2026-12-24 8:15 pm ET; calls from games that kick off before release are not saved.

Grading comes with the screen and must handle, from the history and the final roster:
- a call counts from the last row before the first kickoff of its two players; one gone earlier with neither player locked was taken back
- one call per lineup spot: a later call for the same starter or the same bench player replaces an earlier one only if the earlier one could still be made
- a call the manager made still counts when the benched player later returns in another slot, or the started player is ruled out after the other kicked off
- the suggested player started over someone else: worth the points against the player who really sat
- a starter the manager had already benched for someone else is not a skipped call
- an empty slot counts as filled only when it really was

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-155](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-122](ADR-122-P6-Home-Build-Choices.md) · [Decisions index](INDEX.md)
