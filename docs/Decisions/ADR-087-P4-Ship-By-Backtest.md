---
title: "ADR-087: Model 2.0.0 ships on a 2026 backtest; missed weeks filled by backtest, labelled"
date: 2026-12-16
tags: [adr, p4, model, accuracy]
status: accepted
---
# ADR-087: Model 2.0.0 ships on a 2026 backtest; missed weeks filled by backtest, labelled

## Context
[ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) planned to ship model 2.0.0 after it had run in shadow beside 1.0.0 through game weeks, with the worker running (backlog P-27). The worker only runs while the owner's laptop is on, so only week 13 was recorded live; week 14 was missed. Meanwhile the evidence for 2.0.0 is already large: four test seasons walk-forward, where the ship rule ([ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)) passes in half, full and standard PPR. The one condition left is "2026 not worse", which needs the 2026 weeks.

## Options considered
**The same example:** the Accuracy page for the owner's league, 2026 weeks 1-14.

| Option | Game days needed | 2.0.0 live | Accuracy page |
|---|---|---|---|
| **A: 2026 look by backtest; missed weeks filled by backtest, labelled** | no | now | every week, missed ones marked "backtest" |
| B: the same, filled weeks unlabelled | no | now | every week, looks live but is not |
| C: keep ADR-081's plan | weeks 15-18 | early January | only weeks the laptop was on |

## Decision
Owner, 2026-12-16: **A.**

1. **The 2026 look is a backtest.** `python -m app.scripts.look_2026` runs the model walk-forward over the 2026 weeks played so far exactly as on the test seasons (trained on 2016-2025, retrained before weeks 1, 5, 9 and 13 with the earlier 2026 games; features never look at a kickoff or later), and reads the ship rule with those weeks as its 2026 condition ([Ship Report 2026](../Build-Plan/Ship-Report-2026.md)). If it passes, 2.0.0 ships.
2. **Missed weeks are filled by the same backtest.** `--backfill` stores frozen 2.0.0 rows with `projections.source = "backtest"` for every followed league's scoring and each 2026 week with no frozen 2.0.0 rows. They are graded like any row and count on the Accuracy page, where each such week is labelled "backtest" with a note; they never appear on a matchup, lineup or player screen (`versions.choose_projections` skips them), because no user saw them before kickoff.

## Why
The four test seasons already hold the evidence; the shadow run was there to catch problems in the live path, and that path is already exercised by the hourly compute in shadow (since 10c). A backtest of 2026 is the same test the ship rule was written for. Labelling keeps the Accuracy page truthful: its promise is "nothing here uses hindsight", and a backtest row uses none, but it was not made by the running app.

## Trade-offs accepted
Backtest rows lack what the live app adds near kickoff (game-day injury statuses, news): they were made from the stored injury reports and depth charts for that week. Only skill players are backfilled (kickers and defenses keep 1.0.0's method until step 12), and only players with a game (the walk-forward's rows), so a backfilled week has fewer graded players than a live one. The test-season evidence is the cached run from ADR-069; M-38 (estimated lines for games with none posted) came after it and only touches games without a line.

## Result
`app/scripts/look_2026.py`, `ml_walk_forward(..., detail=True)`, migration `5b7e1c0a9d42` (`projections.source`), `versions.choose_projections`, `views.accuracy_view` (`AccuracyWeek.source`), the Accuracy page label; tests in `tests/unit/test_versions.py` and `tests/integration/test_projections_and_views.py`.

Related: [ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) · [ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
