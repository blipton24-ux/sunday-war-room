---
title: "ADR-125: Lineup rows: live points once a game starts, tags only on rows that change"
date: 2026-12-17
tags: [adr, design, p6, lineup]
status: accepted
---
# ADR-125: Lineup rows: live points once a game starts, tags only on rows that change

## Context
A player whose game had started kept showing his pre-game projection (backlog U-04), though the API already returns `game_status`, `live_points` and `game_detail` for each row. DESIGN.md's player row ends with a START / SIT / CLOSE tag, and it was open which Lineup rows get one.

## Options considered
| Choice | Options, on the same example (Chase in the 3rd quarter with 14.2, projected 16.1) | Picked |
|---|---|---|
| Row in a game | A points so far in bold with the clock ("14.2 · 3rd 4:12"), the projection muted ("proj 16.1"), a lock icon; after the game "Final 21.4"; B keep 16.1 and add an "In progress" tag; C only "Locked" | A |
| Verdict tags | A only rows that change: SIT on the starter the call benches, START on the bench player it starts, CLOSE on a Questionable starter; B every starter START and every bench player SIT; C no tags | A |

## Decision
Rows in a game show points so far, the clock, the muted projection and a lock; final games show "Final" and the points. Only rows the call or the Questionable advice touches carry a tag.

## Why
- The row shows the most current true number; the lock explains why he is in no swap (locked players are kept out of swaps in `app/model/lineup.py`).
- A tag on every row says nothing; on few rows it points at the change (DESIGN.md: color carries meaning).

## Trade-offs accepted
Live points update with the existing live refresh; the full live view stays on Matchup (step 4).

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [ADR-044](ADR-044-Live-Data-Sources.md) · [ADR-082](ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
