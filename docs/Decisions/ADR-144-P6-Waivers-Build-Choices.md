---
title: "ADR-144: How Waivers is built"
date: 2026-12-18
tags: [adr, p6, waivers, api]
status: accepted
---
# ADR-144: How Waivers is built

## Context
Building the Waivers design (ADR-140 to ADR-143) needed four choices that the design did not settle: where the lineup and bench lists come from, how a bench upgrade is valued, where the button points, and what Home does with the new list.

## Options considered
| Choice | Options, on the same example (Week 10, Fixture League) | Picked |
|---|---|---|
| Lists | **A** one endpoint, `GET /api/v1/leagues/{id}/waivers`, now returns both lists in `players`, each row tagged `section` ("lineup" or "bench"); **B** a second endpoint for the bench | A: one request, and the screen needs both at once |
| Bench value | **A** a free agent's points over the horizon minus the weakest droppable bench player's (player against player); **B** the lineup gain from adding him | A: B is zero for a player who does not start, which is the case the owner asked to see. The cost is that injury cover is not modelled (ADR-141) |
| Button target | **A** the league's free-agent page on the platform (`sleeper.com/leagues/{id}/players`, ESPN's add-players page); **B** the team page as Lineup's button does | A: a claim starts from the free-agent list. Not yet opened on real leagues (V-61) |
| Home's waiver tip | **A** the best lineup row only; **B** the best row of either list | A: Home's tip is a lineup add, as ADR-122 decided |

## Decision
All A. The rules live in `bench_upgrades` (`api/app/model/value.py`) and the cutoffs in `api/app/services/waivers.py` (0.5 a week for a lineup add, 1 a week for a bench upgrade, 40 rows each). New response fields: `section` and `drop_points_per_week`. The web words and links are pure functions in `web/src/lib/waivers.ts`; the screen is `web/src/app/(app)/waivers/page.tsx` with parts in `web/src/components/waivers.tsx`. The shared player avatar gained an `onBrand` option (a plain card-colored disc) because a team tint over Volt failed the dark-theme contrast check. Home's lines were rewritten as sentences with the same rule (ADR-142): `waiverSub`, `tradeSub` and `newsSub` in `web/src/lib/home.ts`.

## Added with the player sheet (2026-12-19)
The sheet and the desktop panel are the ones Lineup built (ADR-127, ADR-128), reused as they are. A waiver player is not on the roster, so `WaiverSheet` and `WaiverPanel` (`web/src/components/waivers.tsx`) take the full player line from the existing projection endpoint, which answers for any player, and show what the row already knows until it arrives (`lineFromRef` in `web/src/lib/waivers.ts`). No new endpoint. The sheet shows this week's projection and reasons for the current week, while the rows show points a week over the horizon, so the two can differ on Rest of season. The sheet's own text lost its middle dots (ADR-142) and no longer says "No projection yet" while the details are still loading.

## Why
- One request and one list type keep the screen, Home and the tests reading the same numbers.
- A player-against-player bench comparison is the only measure that can see a free agent who would not start.

## Trade-offs accepted
Bench upgrades say nothing about injury cover or bye weeks beyond the points over the horizon. This week's view is empty in the seeded test world (V-60).

Related: [Waivers screen spec](../Specs/Waivers-Screen.md) · [ADR-140](ADR-140-P6-Waivers-Leads-With-One-Call.md) · [ADR-141](ADR-141-P6-Waivers-Bench-Upgrades.md) · [ADR-143](ADR-143-P6-Waivers-Design.md) · [ADR-122](ADR-122-P6-Home-Build-Choices.md) · [Decisions index](INDEX.md)
