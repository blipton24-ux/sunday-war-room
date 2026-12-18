---
title: "ADR-119: What Home shows"
date: 2026-12-17
tags: [adr, design, p6, home]
status: accepted
---
# ADR-119: What Home shows

## Context
With Home as an attention list (ADR-118), the owner chose what can appear on it, from a list of features ranked by how much new work they need.

## Options considered
| Option | Example on Home | Work | Chosen |
|---|---|---|---|
| Waiver tip | "Jaydon Blue: free agent, +9.3 pts/wk, bid $26-44" | Already computed | Yes |
| Best trade idea | "Give Etienne, get Mayfield: +1.3 pts/wk" | Already computed | Yes |
| Player news | "Hockenson (Q): limited Friday, Rotowire, 2h ago" | Already computed | Yes |
| Locks soon | "Chase plays Thursday 8:15 pm, lineup locks in 3h" | Already computed | Yes |
| All leagues on one Home | "Fixture League: 2 swaps. Office League: you're set." | Medium | Yes |
| Last week's recap | "Week 9 final: won 152-84. Best call: starting Love (60.4)" | Small | Yes |
| Bye-week planner | "Week 11: 3 starters on bye" | Small | No |
| Playoff chances | "68% to make the playoffs" | Large | Yes, as a ring ([ADR-120](ADR-120-P6-Home-Rings.md)) |

## Decision
Home's to-do list holds lineup fixes, injuries, waiver tips, the best trade idea, player news and "locks soon", each shown only when it matters and ranked by importance in one list, not as separate cards. Home covers every league the user follows, and after a week ends it shows last week's recap.

## Why
- These items are all things a manager may act on; nothing repeats another screen.
- The owner follows more than one league, so one Home for all of them saves the most time.
- The owner's call (2026-12-17).

## Trade-offs accepted
Loading every league makes Home heavier than one league's screens; the bye planner is left out for now.

Related: [Home screen spec](../Specs/Home-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
