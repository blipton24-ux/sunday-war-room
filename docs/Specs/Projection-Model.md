---
title: "Projection Model"
date: 2026-11-08
tags: [spec, model, data-science]
aliases: [Model spec]
---
# Projection Model

## Purpose
How No Huddle predicts a player's fantasy points, and the rules that keep those numbers honest. The model is our own, built on free nflverse data ([ADR-008](../Decisions/ADR-008-Own-Projection-Model.md)).

**Live model: 2.1.0**, for every position, since 2026-12-16. In one sentence: XGBoost predicts the *stats* (targets, carries, yards, touchdowns), and each league's own scoring turns them into points.

## How good it is
Average miss in points, half PPR, startable players, four seasons the model had never seen (2022-2025), games where the player got hurt left out ([ML Evaluation Report](../Build-Plan/ML-Evaluation-Report.md)). Lower is better.

| | Average miss |
|---|---|
| **Our model (2.x)** | **5.47** |
| Sleeper's projections (on the games it also projected) | 5.48 |
| Our first model (1.0.0) | 5.72 |
| A plain season average | 5.98 |

- **On 2026, weeks 1-14:** 5.60 against 1.0.0's 5.89 ([Ship Report 2026](../Build-Plan/Ship-Report-2026.md)).
- **Kickers** 3.94 to 3.67 and **defenses** 4.63 to 4.21, top 12 each week ([Ship Report K and DEF](../Build-Plan/Ship-Report-K-DEF.md)).
- **Known weak spot:** Sleeper still orders running backs and receivers a little better than we do (backlog M-28).

## Versions
| Version | Method | State |
|---|---|---|
| 1.0.0 | Hand-written recipe: recent average × opponent × role | Live 2026-11 to 2026-12-16; now only the fallback |
| 1.1.0 | 1.0.0 with tuned running-back settings | Removed 2026-11-14 ([ADR-060](../Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md)) |
| 2.0.0 | XGBoost for QB, RB, WR and TE | Shipped 2026-12-16 ([ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)) |
| **2.1.0** | 2.0.0 plus its own models for kickers and defenses | **Live** since 2026-12-16 ([ADR-088](../Decisions/ADR-088-P4-Kickers-And-Defenses-2-1-0.md)) |

## Inputs
- **nflverse** (through one source module that fails loudly if a file or column disappears): weekly stats, snap counts, schedules with betting lines, injury reports and reserve lists, depth charts, draft picks and birth dates, and counts from play-by-play. Training uses every season from 2016 ([ADR-062](../Decisions/ADR-062-P4-Training-History-From-2016.md)).
- **Sleeper and ESPN:** rosters, league scoring rules, injury status, game-day inactives, return dates.
- **Never an input:** other companies' projections ([ADR-066](../Decisions/ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md)) and news text ([ADR-069](../Decisions/ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md)).

## Output
Per player, week and scoring setup: `points`, a range (`p10`, `p50`, `p90`), the reasons (`factors`), `p_play` and `expected` for a player who may sit, `model_version`, and which training made it.

## How 2.1.0 works
Explained from zero in [Machine learning and XGBoost](../Concepts/Machine-Learning-and-XGBoost.md); code in `api/app/model/ml/`.

1. **Feature table** (`features.py`): one row per player-week, every value known before kickoff: his share of the targets and carries, snaps, efficiency, age and draft pick, team volume, betting market, what the opponent allows, injuries, depth chart, dome or not. The same code serves the backtest and the live app.
2. **Predict the stats** (`train.py`, `targets.py`): per position, how *much* he does (targets, carries, pass attempts) and how *well* he does it (catch rate, yards per catch, touchdowns per chance). Much × well = expected stats.
3. **Score them** with the league's own rules. Rules that pay in steps ("1 point per full 10 yards") and bonuses score their expected value, using a learned spread around each stat ([ADR-064](../Decisions/ADR-064-P4-Spread-Aware-Scoring-Of-Predicted-Stats.md)). Rules we can't score are listed on screen, never dropped silently.
4. **Will he play?** Out, IR, PUP and Suspended are 0. A Questionable player is projected as if he plays, trimmed a little, with his fitted chance of playing beside it, from his status and practice reports ([ADR-068](../Decisions/ADR-068-P4-Questionable-Players-Projected-If-Playing.md), [ADR-069](../Decisions/ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md)).
5. **Ranges:** the bad-day to big-day range holds the real score about 80% of the time. It is fitted from the model's own past misses, per position, scoring family and size of projection ([ADR-079](../Decisions/ADR-079-P4-Ranges-Per-Scoring-Family.md), [ADR-092](../Decisions/ADR-092-P4-Ranges-Per-Projection-Band.md), [Ranges Report 2.1.0](../Build-Plan/Ranges-Report-2.1.0.md)).
6. **Reasons:** the projection against his usual, then each reason as an arrow with one real fact ("28% of the targets lately, usually 23%") ([ADR-084](../Decisions/ADR-084-P4-Explanations-As-Directions-With-Facts.md)).
7. **Missing betting line:** estimated from both teams' scoring and home field, because the model never saw a game without one ([ADR-085](../Decisions/ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md)).
8. **Kickers and defenses** (`team.py`): kickers from field-goal tries and make rate in three distance bands plus extra points; defenses from sacks, takeaways, touchdowns, points and yards allowed. Our defense scoring matches ESPN's in 290 of 293 games ([ADR-093](../Decisions/ADR-093-P4-Defense-Scoring-From-Play-By-Play.md)).

**Retraining:** every Tuesday, on everything played so far. A new training goes live only through a sanity gate: complete, not worse on its held-back season, no sudden shift at a position ([ADR-076](../Decisions/ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md)).

## Where the numbers are used
- **Lineup:** the best legal lineup under the league's slots (exact assignment, so overlapping flex slots work). Players under a 50% chance to play are benched with a note, and may-not-play or late players go in FLEX ([ADR-082](../Decisions/ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md)). Swaps under 0.5 points are not shown ([ADR-126](../Decisions/ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md)).
- **Win chance:** both lineups simulated 10,000 times from each player's range; a player who may sit scores 0 in that share of the draws. Players are drawn independently (a quarterback and his receivers should move together: backlog M-07).
- **Rest of season** (waivers, trades, Rankings): the weekly model carried across the league's remaining weeks with only what is known now; real opponents, byes as 0, fantasy playoff weeks count 1.5 times. A long injury lasts at least until ESPN's return date ([ADR-089](../Decisions/ADR-089-P4-Return-Dates-Only-Extend.md)). It beats a player's season average at every position, with quarterbacks a tie, so no separate long-range model was built ([ROS Evaluation Report](../Build-Plan/ROS-Evaluation-Report.md)).
- **Value:** points a week over the last starter at his position in this league ([ADR-077](../Decisions/ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md)), turned into Rankings' 0-100 number on an S-curve ([ADR-091](../Decisions/ADR-091-P4-Rankings-Value-On-An-S-Curve.md)).

## Integrity rules (non-negotiable)
- **Frozen at kickoff:** a projection is never overwritten once that player's game starts.
- **Genuine-only grading:** accuracy counts only projections computed before kickoff. Weeks the app missed are filled by backtest, labelled so on the Accuracy page, and never shown on a matchup ([ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)).
- **`model_version`** on every row, bumped in the same commit as any math change. Never compare or subtract projections from different versions.
- **Nothing from the future:** a test scrambles every result from the projected week on and fails if any input moves.
- **Two seasons in play:** the season the stats come from and the season being played are named separately and never assumed equal.
- **Fail loudly** if an nflverse file or column disappears; never fall back silently to an older season.

## How a change ships
Backtest on past seasons, walking forward week by week ([Backtesting and measuring](../Concepts/Backtesting-and-Measuring.md)). A change ships only if it is better beyond chance on startable players over 2022-2025, better in at least three of those four seasons, no worse than 0.05 at any position, and not worse on the current season ([ADR-061](../Decisions/ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)). Rank accuracy and range coverage are reported beside it. Ideas tried and not kept are in the [backlog](../Build-Plan/Improvement-Backlog.md)'s Done list: a wider settings grid, training from 2013, red-zone usage, a changed-teams flag, a blend with 1.0.0.

## The 1.0.0 method (fallback)
Still runs when the machine-learning model has no projection for a player. Code: `api/app/model/projection.py`; results: [Backtest Report](../Build-Plan/Backtest-Report.md).
- **Baseline:** recent games weighted more (half-life 4 games), blended with last season's average, which counts like 3 games. No history: the 30th percentile of his position.
- **Opponent:** at most ±25%, faded early in the season. **Role:** snap share over the last 2 games against the season, at most ±15%.
- **Injury:** Out, IR, PUP and Suspended 0; Doubtful × 0.25; Questionable × 0.92; a backup quarterback × 0.25.
- **Ranges** (`calibration.json`): fitted in half PPR and used for every scoring.

## Status
Live and complete as of 2026-12-16; P4 merged 2026-12-17 (PR #3). Open: watching the scheduled jobs through real game days ([Verification Gaps](../Build-Plan/Verification-Gaps.md) V-47, V-48), and the model rows of the [Improvement Backlog](../Build-Plan/Improvement-Backlog.md): M-28 ordering, M-33 new signals, M-36 full-practice chance, M-43 defense fumble returns, M-44 players nflverse lists at another position.

Related: [ADR-060](../Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md) · [ADR-061](../Decisions/ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Lessons from Old Projects](../Lessons-from-Old-Projects.md) · [Data Model](Data-Model.md) · [Testing Levels](../Concepts/Testing-Levels.md)
