---
title: "ADR-157: Accuracy counts rostered players who played, compared with a season-average guess"
date: 2026-12-21
tags: [adr, p6, ui, accuracy]
status: accepted
---
# ADR-157: Accuracy counts rostered players who played, compared with a season-average guess

## Context
Live weeks graded every rostered player, backtest weeks only those who played. In a full PPR league that made week 15 read 4.23 and look like the best week of 2026; 51 of its 284 players had no stats, 41 of them projected under 1 point. Counted like the other weeks it is 4.95, behind weeks 9, 11 and 13. A bare miss also says nothing about whether it is good.

## Options considered
**The same example:** that league's week 15.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Everyone rostered | 4.23: a player who is out, projected 0, counts as a perfect projection | No change | Injuries make the app look better; not the same as past weeks |
| **Rostered and played** | 4.95 on 233 players | Same rule every week | Deep bench players still pull the miss down |
| Startable and played | 5.39 on 108 players | Only players you would start | A higher number, and a cutoff to explain |

## Decision
Owner, 2026-12-21: **every rostered player who played**, in live and backtest weeks alike. The miss is compared with **the app's own usual week and a simple guess**, each player's season average so far (weeks 2-14 in that league: 5.2 against 5.8). Other companies' projections stay out of the app: [ADR-066](ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md) holds, and covers ESPN's too.

## Why
One rule for every week is what makes weeks comparable. The simple guess shows what the projections add, from our own data.

## Trade-offs accepted
A player expected to play and scratched late counts as neither right nor wrong (3 players projected 5 or more in that week). Week 1 has no season average, so it shows only the app's number. Players nflverse lists at another position (Travis Hunter, fullbacks) have no stats loaded and would be left out: backlog M-44.

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-155](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-066](ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md) · [Decisions index](INDEX.md)
