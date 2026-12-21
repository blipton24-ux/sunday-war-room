---
title: "ADR-092: Range spreads fitted per projection band"
date: 2026-12-16
tags: [adr, p4, model, ranges]
status: accepted
---
# ADR-092: Range spreads fitted per projection band

## Context
Backlog M-39: on the owner's two leagues, 2026 weeks 1-14, results landed inside the 80% range only 74-76% of the time. Breaking coverage down by projected points showed why. Each position's range used one set of standardized-residual quantiles ([ADR-079](ADR-079-P4-Ranges-Per-Scoring-Family.md)), fitted on every player-week. Most rows are players projected under 5 points, so they set the spread: their ranges were too wide and everyone else's too narrow. The 80% overall was the average of the two errors. The same pattern holds on held-out 2022-2025, so it was the method, not a 2026 quirk.

## Options considered
Held out (each test season checked by ranges fitted on the others), half PPR, QB/RB/WR/TE; 2026 checked by ranges fitted on 2022-2025.

| Projected points | One spread, 2022-2025 | **Per band, 2022-2025** | One spread, 2026 | **Per band, 2026** |
|---|---|---|---|---|
| Under 5 | 84% | **80%** | 85% | **81%** |
| 5-10 | 74% | **80%** | 74% | **81%** |
| 10-15 | 77% | **80%** | 76% | **79%** |
| 15 and up | 79% | **79%** | 78% | **78%** |

- **Per band:** quantiles for under 5, 5-10, 10-15 and 15 and up. Tested as above.
- **A smooth curve:** no step at a band edge; more work, not tested, expected to cover about the same.
- **Leave it:** record the finding and fix it after the season.

## Decision
Owner, 2026-12-16: per band. For QB, RB, WR and TE the z quantiles are kept per projection band (`BAND_EDGES`, `BANDED_POSITIONS` in `app/model/distribution.py`); a band with fewer than 200 rows keeps the position's overall quantiles. Kickers and defenses already covered 79-81% and keep one set. `ranges-2.1.0.json` is refitted from the same runs (`python -m app.scripts.fit_ranges`); the scale line and every other number are unchanged. The 2026 backtest rows got their new ranges from `python -m app.scripts.refresh_backtest_ranges --write`; a projection made before kickoff is never rewritten.

## Why
An 80% range should hold 80% at every projection size, above all for the players a manager starts. The fix redistributes width: typical RB and WR ranges grow (half PPR median 10.8 to 12.1 points) and deep backups' shrink.

## Trade-offs accepted
A range steps slightly at a band edge (9.9 vs 10.1 points). On the Accuracy page, which counts only players rostered today, coverage rose from 77.1% to 78.7% (one ESPN league) and 75.6% to 77.2% (the other), not to 80%. The rest is hindsight in the sample: a player is often rostered now because he beat his projections earlier, so misses above the range (12-13%) outnumber misses below (9-10%). Across all players every band is about 80%.

Related: [ADR-079](ADR-079-P4-Ranges-Per-Scoring-Family.md) · [Ranges Report 2.1.0](../Build-Plan/Ranges-Report-2.1.0.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
