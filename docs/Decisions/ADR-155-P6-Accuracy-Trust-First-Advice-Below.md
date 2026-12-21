---
title: "ADR-155: Accuracy leads with trust, the advice record below it"
date: 2026-12-21
tags: [adr, p6, ui, accuracy]
status: amended
---
# ADR-155: Accuracy leads with trust, the advice record below it

## Context
The Accuracy screen opened with a paragraph of rules, three numbers of equal weight and two tables, and never said whether the numbers were good. It needed one main job, which decides what goes first and what is cut.

## Options considered
**The same example:** 2026 week 15 in a full PPR league, average miss 4.95 points; the app's lineup calls in that league went 4 of 10, 10.5 points worse, while in another league they went 13 of 15, 120 points better.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Trust first, advice below** | "Week 15: missed by 5.0 points a player" on top, then "4 of 10 calls right" | Steady headline: 233 players behind it | The personal part comes second |
| Advice first | One league opens on "13 of 15 right", the other on "4 of 10 right", from the same projections | Most personal | About one call a week, mostly luck |
| Two tabs | Advice hidden behind a tap | Tidy | The second tab is easily missed |
| Model report | "RB missed by 5.3, ran 0.2 low" | Useful for tuning | Means little to a manager |

## Decision
Owner, 2026-12-21: **trust first, advice below, on one screen**. Under them only a list of weeks and a list of positions. The high or low lean leaves the screen, and there is no list of the biggest misses. On desktop the trust part, weeks and positions fill the main column and the advice record, with its calls open, the right column ([ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)).

## Why
Hundreds of player-games a week make the miss a steady number; a handful of calls does not. Each part answers one question.

## Trade-offs accepted
The lean stays only in the model reports. Without named misses the screen is all averages.

## Amended
2026-12-21: the order (calls now lead) and desktop column changed by [ADR-160](ADR-160-P6-Accuracy-Poster-Wall.md) after the design rounds.

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-156](ADR-156-P6-Lineup-Calls-Replayed-Then-Saved.md) · [ADR-157](ADR-157-P6-Accuracy-Who-Counts-And-Compared-With-What.md) · [Decisions index](INDEX.md)
