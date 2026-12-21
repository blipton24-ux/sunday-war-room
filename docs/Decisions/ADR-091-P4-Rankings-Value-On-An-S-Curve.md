---
title: "ADR-091: The Rankings value on an S-curve whose middle sits above the last starter"
date: 2026-12-16
tags: [adr, p4, ui, rankings, rest-of-season]
status: accepted
---
# ADR-091: The Rankings value on an S-curve whose middle sits above the last starter

## Context
[ADR-090](ADR-090-P4-Rankings-Screen.md) put the rest-of-season value on a log curve where every player at or below the last starter is 0. In one of the owner's ESPN leagues, week 15, that gave 651 of 752 players a value of 0, so a bench player one point a week below the last starter (Keenan Allen, -1.1) looked the same as a third-string tight end (John Bates, -8.0).

## Options considered
**The same example:** that league, week 15, half PPR; the best edge over the last starter is Jahmyr Gibbs's +11.7 points a week.

| Player (edge / week) | Log (ADR-090) | S, middle at the last starter | **S, middle a quarter of the best edge above** | Cubic |
|---|---|---|---|---|
| Gibbs (+11.7) | 100 | 100 | **100** | 100 |
| Ashton Jeanty (+8.0) | 86 | 93 | **87** | 66 |
| Brock Purdy (+4.6) | 68 | 80 | **67** | 53 |
| Dak Prescott (+1.9) | 42 | 65 | **48** | 50 |
| Keenan Allen (-1.1) | 0 | 45 | **29** | 50 |
| Dylan Sampson (-2.4) | 0 | 38 | **22** | 50 |
| John Bates (-8.0) | 0 | 13 | **6** | 44 |
| Top 12 range | 100-80 | 100-89 | **100-79** | 100-59 |
| Players at 40-59 | 28 | 121 | **54** | 514 |

- An S-centered on the last starter bunches the stars at 89-100.
- A cubic (flat in the middle) separates only the top two and pins about 500 players at 49-51, where bench and waiver choices are made.
- Moving the S's middle above the last starter puts the good players on its steep part.

## Decision
Owner, 2026-12-16: `value = 100 x S(edge) / S(best edge)`, with `S(x) = 1 / (1 + e^(-(x - middle) / width))`, middle = 1/4 of the best edge and width = 1/3 of it (`MIDDLE_SHARE`, `WIDTH_SHARE` in `app/services/rankings.py`). The last starter lands near 35. The shares scale with each league, so a standard-scoring league with smaller edges gets the same shape.

## Why
The stars stay as spread out as on the log curve (top 12: 100-79), and every player below the last starter gets a value that falls gradually toward 0 instead of a flat 0.

## Trade-offs accepted
A value no longer reads as "0 means not a starter": the last starter is about 35. Players far below him still sit near 0-10, which is right for players nobody would start.

Related: [ADR-090](ADR-090-P4-Rankings-Screen.md) · [ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
