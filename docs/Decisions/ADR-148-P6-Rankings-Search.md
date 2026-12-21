---
title: "ADR-148: Rankings has a search box"
date: 2026-12-20
tags: [adr, p6, ui, rankings]
status: accepted
---
# ADR-148: Rankings has a search box

## Context
Rankings shows about 750 players, 100 at a time behind "Show more". Looking up one player who is not near the top, the usual reason to open the screen while weighing a trade, meant scrolling and pressing "Show more".

## Options considered
**The same example** (made-up ranks): a 12-team half-PPR league, week 15; suppose Kyle Pitts is 140th overall.

| Option | Finding Pitts | Upside | Downside |
|---|---|---|---|
| **A. A search box** | Type "pitts": his row alone, still ranked 140 | Any player in a few letters | One more control on the screen |
| B. Scroll only | Scroll and press "Show more" once to reach 140 | Fewer controls | Slow for anyone past the first 100 |

## Decision
Owner, 2026-12-20: **A**. A search box above the list narrows it to players whose name contains the typed text, ignoring case and accents, each row keeping his real rank. It works together with the position and owner filters ([ADR-147](ADR-147-P6-Rankings-Owner-Filter.md)).

## Why
A lookup is the screen's main use ([ADR-146](ADR-146-P6-Rankings-Is-A-Reference-List.md)), and search makes any player a few letters away, wherever he ranks.

## Trade-offs accepted
Search runs on the screen over the list already loaded (about 750 rows), so no API change and no wait while typing. It matches names only, not NFL or fantasy team names.

Related: [Rankings screen](../Specs/Rankings-Screen.md) · [ADR-146](ADR-146-P6-Rankings-Is-A-Reference-List.md) · [ADR-147](ADR-147-P6-Rankings-Owner-Filter.md) · [Decisions index](INDEX.md)
