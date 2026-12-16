---
title: "ADR-088: Kickers and defenses get their own models; model 2.1.0"
date: 2026-12-16
tags: [adr, p4, model]
status: accepted
---
# ADR-088: Kickers and defenses get their own models; model 2.1.0

## Context
Model 2.0.0 ([ADR-087](ADR-087-P4-Ship-By-Backtest.md)) covered QB, RB, WR and TE. Kickers and defenses kept the 1.0.0 method (season averages with multipliers), whose rank accuracy on held-out 2025 was 0.13 for kickers and 0.17 for defenses (backlog M-04). The owner's two ESPN leagues also score defense rules the data did not carry: yards-allowed tiers (`YA100` +5 to `YA550` -7), two-point returns and one-point safeties ([ADR-078](ADR-078-P4-Trim-Step-7-Scoring-Rules-To-Step-12.md)).

## Options considered
The owner's decisions, each asked with the same example (a defense in the owner's ESPN league):

| Question | Chosen | Not chosen |
|---|---|---|
| Ship K and DEF together or separately | **Separately**: each must pass on its own | together |
| Source of defense yards allowed | **Play-by-play** (already downloaded, ADR-071) | box-score team stats |
| Weather for kickers | **Left out for now** (backlog M-41) | recorded weather in training |
| Range tiers under a spread (1-6, 7-13 leave gaps) | **Fixed everywhere**: each range reaches half a unit either side | fixed for K and DEF only |
| Scoring the ship rule is read in | **Both** Sleeper half PPR and every followed league's scoring | Sleeper half PPR only |
| A position that fails | one more try, then decide | keep 1.0.0 and move on |
| Version label | **2.1.0 for every position**, 2026 weeks backfilled as labelled backtest rows | keep the 2.0.0 label |

## Decision
1. **Same method as 2.0.0** ([ADR-060](ADR-060-P4-Machine-Learning-Stats-Then-Score.md)): XGBoost predicts stats, each league's scoring turns them into points. Kickers: field-goal tries and make rate in three distance bands (0-39, 40-49, 50+; the finer bands get the band's tries by their league-wide share) and extra-point tries and rate. Defenses: sacks, interceptions, fumble recoveries, defensive and special-teams TDs, safeties, blocked kicks, points allowed and yards allowed; forced fumbles, two-point returns and one-point safeties at league-average rates. Tiers are scored over a learned spread ([ADR-064](ADR-064-P4-Spread-Aware-Scoring-Of-Predicted-Stats.md)). Inputs: `ml/team_features.py` (betting lines, dome, the team's and opponent's recent games, the kicker's own make rates). Code: `ml/team.py`.
2. **Defense counts from play-by-play** (`nflverse.defense_counts`): yards allowed on scrimmage plays, two-point returns, one-point safeties. Checked against ESPN: the owner's leagues' defense points match exactly in 272 of 293 games, weeks 1-14 (M-40 lists the rest).
3. **Tested like 2.0.0** ([ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)): walk-forward 2022-2025 and the 2026 weeks, against 1.0.0 on the same games, startable = each week's top 12. Both pass in every format ([Ship Report K and DEF](../Build-Plan/Ship-Report-K-DEF.md)): kickers 3.94 to 3.67 average miss in half PPR (2022-2025), defenses 4.63 to 4.21 in half PPR and 4.91 to 4.57 in the owner's ESPN scoring; 2026 better in every format.
4. **2.1.0 for every position.** One training holds the skill, kicker and defense models (`team.train_with_team`); the Tuesday gate requires all of them and compares K and DEF averages too. Ranges `ranges-2.1.0.json`: kickers and defenses fitted on their walk-forward (80% inside, held out); the skill positions refitted from the 2.0.0 test run. The 2026 weeks played before the ship are backfilled as `source = "backtest"` rows ([ADR-087](ADR-087-P4-Ship-By-Backtest.md)).

## Why
Both positions beat 1.0.0 beyond chance in the pooled test seasons and are not worse in 2026, in the scoring the owner plays. One version label for one method keeps the Accuracy page honest: the two fixes below change every position slightly, so the rows they produce are not 2.0.0's.

## Trade-offs accepted
- The first test run found a bug in how spreads are fitted: when the slope was clipped, the level of the unclipped fit was kept, which gave 2022's defense yards allowed a spread of about +-675 yards and pushed ESPN defense projections up about 2 points. Fixed (`fit_spreads` refits the level for the clipped slope) and rerun before shipping; the skill models get the fix at their next training, where it touches only QB passing-yard bonuses in practice.
- Explanations ("why this number") came the same day, after the ship (backlog M-42): the same method as the skill positions ([ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md)), against the last 5 games, with the kicker's tries as "Kicking chances", his make rates as "Kick accuracy", a defense's own play as "Defense's form" and the offense it faces as "Opposing offense" (`explain(..., team=True)`).
- The skill ranges were fitted on 2.0.0's test run; 2.1.0's skill projections differ only by the two fixes.
- Backtest kicker rows use a 100% chance to play (their injury reports are not used in backtest).

## Result
`ml/team.py`, `ml/team_features.py`, `ml/walk_forward.team_walk_forward`, `scripts/evaluate_team.py`, `services/shadow.team_rows`, `services/model_gate` (K and DEF in the shift check), `ml/gate.complete_reasons`, `scripts/fit_ranges.py --team-cache`, `scripts/look_2026.py` (K and DEF in the backfill), `ranges-2.1.0.json`, `train.METHOD_VERSION = "2.1.0"`.

Related: [ADR-087](ADR-087-P4-Ship-By-Backtest.md) · [ADR-078](ADR-078-P4-Trim-Step-7-Scoring-Rules-To-Step-12.md) · [ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
