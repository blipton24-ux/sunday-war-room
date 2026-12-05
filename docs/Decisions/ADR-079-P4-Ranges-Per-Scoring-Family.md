---
title: "ADR-079: Ranges refit on the ML model per scoring family, checked season by season, refit once a season"
date: 2026-11-30
tags: [adr, model, ranges, p4]
status: accepted
---
# ADR-079: Ranges refit on the ML model per scoring family, checked season by season, refit once a season

## Context
Every projection carries a range (10th, 50th and 90th percentile) built from past misses by the residual-quantile method ([ADR-031](ADR-031-Approved-Reuses.md), reuse 2; `app/model/distribution.py`), and win probability draws each starter's score from it. The ML model still borrows 1.0.0's ranges, fitted in half PPR on 2023-2025 and checked on the same games. On the ML model's 2022-2025 projections they hold the actual score too often in half PPR (QB 85.6%, TE 82.1%, RB 80.9%, WR 80.6% against a target of 80%) and too rarely for full-PPR receivers (WR 78.2%, TE 78.5%) ([ML Evaluation Report](../Build-Plan/ML-Evaluation-Report.md); backlog M-08). Example: Puka Nacua at 15.0 half PPR shows 6.2 / 12.9 / 28.4 with 1.0.0's receiver fit.

## Options considered

| Part | Options | Chosen |
|---|---|---|
| Scoring | **per scoring family: standard, half and full PPR fitted apart, each league using the family nearest its points per catch (0, 0.5, 1)**; one half-PPR fit for every league (today) | **per family** |
| Checking coverage | **leave one season out: fit on three test seasons, check on the fourth, rotate**; fit and check on the same seasons (how 1.0.0 was measured) | **leave one season out** |
| Refit cadence | **once a season, in the offseason, from the four latest walk-forward seasons**; with every Tuesday retrain (no new out-of-sample misses to fit from) | **once a season** |

## Decision
Owner, 2026-11-30:
- Ranges for QB, RB, WR and TE are refit by the same method on the ML model's walk-forward misses (2022-2025, from the cached evaluation runs), per position and scoring family, and stored as the 2.0.0 calibration beside 1.0.0's; 2.0.0's goes live with the model in step 11, and kickers and defenses keep 1.0.0's fits until step 12. A league uses the family nearest its points per catch.
- Coverage is reported per position and family, fitted on three seasons and checked on the fourth, with both tails (about 10% below the range, about 10% above). The shipped ranges are fitted on all four seasons.
- Ranges are refit once a season, before the season starts, from the four latest walk-forward seasons. XGBoost's own percentile mode is tried only if coverage misses 80% by more than a few points (P4 Build Plan).

## Why
The ML model misses less, so its ranges should be narrower, which sharpens win probability; scoring changes how far scores spread. Checking on a season the fit never saw matches how accuracy is tested. Weekly refits would have no new out-of-sample misses and would make ranges move week to week.

## Result
Built 2026-11-30 (`app/scripts/fit_ranges.py`, `ranges-2.0.0.json`, [Ranges Report](../Build-Plan/Ranges-Report.md)). Checked on held-out seasons, every family and position holds 79.6-80.0% of actual scores, with 10.0-10.4% below and 10.0-10.1% above (borrowed 1.0.0 ranges: QB 85.6%, full-PPR receivers 78.2%). The bands narrow most where the ML model gained most: a 20-point quarterback, half PPR, from 10.0-31.8 to 10.4-30.2 (width 21.8 to 19.8); a 9-point tight end 15.7 to 14.9; a 15-point receiver about the same (6.2-28.4 to 5.6-27.8). A league picks its family by points per catch (nearest of 0, 0.5, 1; `distribution.scoring_family`). The ranges go live with 2.0.0 in step 11.

## Trade-offs accepted
A league with unusual scoring (a tight-end premium, six-point passing touchdowns) uses the nearest family's ranges. Ranges lag a season of change in the game until the next offseason refit.

Related: [ADR-031](ADR-031-Approved-Reuses.md) · [ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md) · [ADR-068](ADR-068-P4-Questionable-Players-Projected-If-Playing.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
