---
title: "ADR-122: How Home is built"
date: 2026-12-17
tags: [adr, p6, home, api]
status: accepted
---
# ADR-122: How Home is built

## Context
Building the Home design (ADR-118 to ADR-121) needed four choices: where the logic lives, what last week's card highlights, how the Strength gauge ranks teams, and when a trade idea is worth showing.

## Options considered
| Choice | Options, on the same example (two leagues, Week 9) | Picked |
|---|---|---|
| Where the logic lives | **A** one `GET /api/v1/home` that gathers every league, ranks the items and applies the order rules (one request); **B** the web page calls the existing endpoints (about 10 requests) and orders items in the browser | A |
| Last week's card | **A** top scorer ("Top scorer: Love, 60.4"); **B** best call: the suggested swap that paid off most when the manager made it ("Tre' Harris over Allen, +22"), else the top scorer | B |
| Strength | **A** each team's best starting lineup, projected points per week for the rest of the season, ranked; **B** total roster value including the bench | A |
| Trade idea on Home | **A** only when it adds at least 1 point a week; **B** always the top suggestion | A |

## Decision
A, B, A, A as in the table.

## Why
- One request is faster on a phone; the ordering rules get Python tests like the rest of the advice and can feed push alerts later (P8).
- The recap shows the advice working when it did, and still says something when it didn't.
- Matchups are won by starters, so strength is measured on the best lineup, not bench depth.
- A tiny trade edge is noise on a "do I need to do anything?" screen; it stays on Trades.
- The owner's calls (2026-12-17).

## Trade-offs accepted
`/home` repeats some work the per-screen endpoints also do.

## Amended in review (2026-12-17)
The app keeps no record of what it suggested during a week, only the final lineup, so "the suggested swap the manager made" can't be checked. The owner chose **close calls only**: a start counts as a call when the best eligible bench player was projected (frozen before kickoff) within 3 points of the starter, or higher; the best call is the close call that beat its bench alternative by the most, in the league's own points per player. With no close call that paid off, the card shows the top scorer. Rejected: any start that outscored its bench option (it praised obvious starts, a QB projected 20 over a WR projected 5), and dropping the best call (loses the "your choice paid off" moment).

Related: [Home screen spec](../Specs/Home-Screen.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [ADR-119](ADR-119-P6-Home-Contents.md) · [API](../Specs/API.md) · [Decisions index](INDEX.md)
