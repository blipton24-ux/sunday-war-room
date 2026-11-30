---
title: "ADR-078: Step 7 trimmed: one last signal (changed teams), and the play-by-play scoring rules move to step 12"
date: 2026-11-30
tags: [adr, model, scope, scoring, p4]
status: accepted
---
# ADR-078: Step 7 trimmed: one last signal (changed teams), and the play-by-play scoring rules move to step 12

## Context
Three step 7 experiments in a row changed nothing beyond chance: a wider settings grid and training from 2013 ([ADR-070](ADR-070-P4-Tuning-Run-Grid-Targets-History.md)), and red-zone usage from play-by-play ([ADR-071](ADR-071-P4-Play-By-Play-Counts-Only.md)). The model ties Sleeper's projections on average miss; the rest of the miss looks like game-day chance. Two planned pieces remained:
- **7d-2**, scoring rules play-by-play unlocks: special-teams fumbles (M-12) and touchdown-distance bonuses (M-17). Checked 2026-11-30: the owner's ESPN league scores 49 rules, and the 17 it cannot score yet are all defense and special-teams rules (yards allowed tiers `YA100`-`YA550`, the kind of each defensive touchdown, one-point safeties, two-point returns); it uses none of M-12's or M-17's touchdown-distance rules.
- **7e**, new signals (M-33): a changed-teams flag, averaged training seeds (training time times three, including every weekly retrain), Next Gen Stats (a new source, only for players above NFL's volume cutoffs), route participation (from 2022 only, so the 2022 test season would have no history: it cannot be graded walk-forward, [ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)).

## Options considered
**The same example:** Puka Nacua's projection and the owner's ESPN league scoring the Rams defense.

| Part | Options | Chosen |
|---|---|---|
| 7d-2 | **A fold into step 12: yards allowed and defensive touchdown kinds from play-by-play, built with the defense model**; B special-teams fumbles and touchdown distances now (no connected league uses them); C defense rules now, before the defense model | **A** |
| 7e | A all four experiments (about 2 sessions); **B the changed-teams flag only (about an hour and one evaluation)**; C skip 7e | **B** |

## Decision
Owner, 2026-11-30:
- **7d-2 folds into step 12.** The play-by-play counts the owner's league needs (yards allowed per defense per game, how each defensive touchdown happened, one-point safeties, two-point returns) are built with the kicker and defense model. M-12 and M-17's touchdown-distance rules stay in the backlog at low priority until a connected league uses them.
- **7e is one experiment:** a flag for a player whose most recent game was for a different team than the one he plays for now (an offseason move or a trade), kept only if it beats noise. Averaged seeds, Next Gen Stats and route participation are dropped from P4 (backlog M-33 keeps them as ideas).

## Why
The 7d-2 work that helps a real league is defense scoring, which belongs with the defense model. After three null results the cheapest plausible signal is worth one test; the others cost a new source, an untestable test, or triple training time for little expected gain. Model 2.0.0 ships about a session sooner.

## Result
**Changed-teams flag (2026-11-30):** 1 when his most recent game was for another team than the one he plays for now (team codes are canonical across seasons, so relocations do not count as moves). Against the model without it, same games (`compare_ml_runs`): half PPR 5.472 to 5.475 (interval -0.010 to +0.016), full +0.002, standard +0.004; better in 2 of 4 seasons; weeks 1-4, where a move should matter most, 5.285 to 5.290; rank accuracy 0.361 to 0.355. **Not kept.** The model's recent-games and season-to-date inputs already follow a player to his new team within a few weeks. With this, step 7 is complete: of its experiments, availability (ADR-068) and practice status (ADR-069) are kept; the wider grid, longer history, red-zone usage and this flag changed nothing.

## Trade-offs accepted
Ideas with a small chance of helping are not tried in P4. Leagues using special-teams fumble or touchdown-distance rules keep seeing them listed as not scored.

Related: [ADR-067](ADR-067-P4-Scope-For-The-Best-Model-Now.md) · [ADR-070](ADR-070-P4-Tuning-Run-Grid-Targets-History.md) · [ADR-071](ADR-071-P4-Play-By-Play-Counts-Only.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
