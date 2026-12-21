---
title: "ADR-090: A Rankings screen, rest of season by value over the last starter, this week by projection"
date: 2026-12-16
tags: [adr, p4, ui, rankings, rest-of-season]
status: accepted
---
# ADR-090: A Rankings screen, rest of season by value over the last starter, this week by projection

## Context
Step 13d put points per week over the last starter ([ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md)) beside players on Waivers and Trades. Those screens show only free agents or one league's rosters; there was no single list of every player in a league, ranked, to see the values side by side.

## Options considered
**The same example:** one of the owner's ESPN leagues, week 15. Jahmyr Gibbs, 22.8 points a week for the rest of the season, +11.7 over the last starting RB; Caleb Williams, 20.1 a week, +3.9 over the last starting QB.

| Rank by | Gibbs vs Williams | Shows |
|---|---|---|
| Rest of season, points per week | Gibbs first (22.8 vs 20.1) | raw scoring |
| **Rest of season, over the last starter** | **Gibbs first (+11.7 vs +3.9)** | **scarcity: positions on one scale** |
| This week's projection | by week 15 alone | start/sit |

## Decision
Owner, 2026-12-16: a **Rankings** screen (in the More menu) with two toggles:
- **Rank by:** *Rest of season*, sorted by points per week over the last starter league-wide at each position (ADR-077, flex slots counted), or *This week*, sorted by the week's projection.
- **Position:** All, QB, RB, WR, TE, Flex (RB, WR, TE), K, DST. In All and Flex each player carries his rank at his position ("RB 2").
- **Value 0-100** (rest of season; *the curve was changed to an S-curve by [ADR-091](ADR-091-P4-Rankings-Value-On-An-S-Curve.md)*), shown large with the edge and points per week beneath: the best edge over the last starter is 100, a player at or below it is 0, on a **log curve**, `100 x log(1 + edge) / log(1 + best edge)`, so each extra point per week counts a little less and the top does not run far ahead. Owner chose log over a straight line (Chase 71) and a square root (Chase 84, but a kicker barely above the last starter gets 7): in one of the owner's ESPN leagues, week 15, Gibbs 100, Chase 88, Purdy 68, Tee Higgins 56, a fringe kicker 2.
- Every projected player in the league is listed, tagged with the fantasy team that has him, "Your team", or "Free agent".

`GET /api/v1/leagues/{id}/rankings?horizon=ros|week` (`app/services/rankings.py`); positions are filtered on the screen.

## Why
Value over the last starter is what makes a cross-position list meaningful; this week's projection answers the start/sit question. Owner tags show at a glance who is available.

## Trade-offs accepted
The list holds every projected player (about 750 in a 12-team league), shown 100 at a time. This week uses the screens' model version only, like Waivers.

Related: [ADR-091](ADR-091-P4-Rankings-Value-On-An-S-Curve.md) · [ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md) · [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
