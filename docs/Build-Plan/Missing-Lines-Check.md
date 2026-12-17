---
title: "Missing betting lines check (2025)"
date: 2026-12-02
tags: [model, data-quality, p4]
---
# Missing betting lines check (2025, half PPR)

## Question
What does a missing betting line do to the model's projections, and how close does an estimated line land?

## Method
Model 2.0.0 (live training 1), 6,037 skill player-games of 2025, each projected with the real line, with the line removed, and with the line removed then estimated from the teams' scoring ([ADR-085](../Decisions/ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md)). Gap = that projection minus the real-line projection.

## Result
| Line | Average gap | Average lean | Off by more than 1 point | Off by more than 3 |
|---|---|---|---|---|
| Removed (before the fix) | 1.60 | +1.55 | 51% | 18% |
| Estimated (the fix) | 0.24 | +0.05 | 4% | 0% |

The estimate against the real lines, per team-game:

| | Average error | Average lean |
|---|---|---|
| Team's implied score | 1.85 | +0.63 |
| Spread | 2.72 | +0.00 |
| Total | 2.60 | +1.27 |

## What we did about it
Games with no line get an estimated one: [ADR-085](../Decisions/ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md) (backlog M-38).

Related: [Improvement Backlog](Improvement-Backlog.md)
