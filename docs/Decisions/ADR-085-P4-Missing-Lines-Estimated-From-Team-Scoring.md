---
title: "ADR-085: A game with no betting line yet gets an estimated line from the teams' scoring"
date: 2026-12-01
tags: [adr, model, data-quality, p4]
status: accepted
---
# ADR-085: A game with no betting line yet gets an estimated line from the teams' scoring

## Context
The step 9 explanations ([ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md)) showed that in week 13 of 2026 two games with no posted line (TB–LAC, MIN–CAR) pushed their players far above usual: Cousins +5.6, McConkey +3.4, Coker +2.4, Hockenson +1.8 (backlog M-38). Every training game since 2016 has a line (2,825 of 2,825), so the trees never learned what a missing one means; XGBoost sends a missing value down the branch it defaulted to in training, here a "high-scoring game" branch. Lines for weeks 14–18 are not posted yet (81 of 2026's games), so projections made early in a week, and step 13's rest-of-season values, would all be affected.

## Options considered
**The same example:** McConkey (LAC at TB), no line posted, usually 6.9, projected 12.9.

| Option | What happens | Covers future weeks | Retrain | Explanation says |
|---|---|---|---|---|
| **A estimate the line from the teams' scoring** | for illustration, a road team scoring about 23 a game against a defense allowing about 22 gets an implied score near 22; the model gets a sensible number | yes | no | "team projected to score 22 (our estimate: no line posted yet)" |
| B read ESPN's odds when nflverse has none | a real line when a book has posted one | no | no | the real line |
| C retrain with lines hidden on some games | the trees learn a "no line" path | yes | yes (about an hour, and the model step 11 judges changes) | "no scoring outlook yet" |

## Decision
Owner, 2026-12-01: **A.** When a game has no posted line, each side's implied score is estimated as a + b × its points scored a game + c × the opponent's points allowed a game + d × home, fitted on the games in the same data that have lines and kick off before the first missing one; spread and total follow from the two estimates. Points a game come from games before this one, this season, leaning on last season's average as four games early on. With fewer than 100 lined games to fit, each side is the average of its scoring and the opponent's allowing, ±0.75 for home field. Games with posted lines are never touched, so training is unchanged and no retrain is needed. The flag `line_estimated` (not a model input) lets the explanation say it is our estimate.

## Why
It fixes every week, including the future ones, without changing the model step 11 will judge; it uses only facts known before kickoff; and the check below shows the estimate lands close to what a real line gives.

## Result
`app/model/ml/features.py` (`scoring_form`, `estimate_lines`, called in `_team_sides`), `build_features(..., fill_lines=True)`, explanation wording in `app/model/ml/explain.py`. Check (`python -m app.scripts.check_missing_lines --season 2025`, [Missing-Lines-Check](../Build-Plan/Missing-Lines-Check.md)): every 2025 skill player-game (6,037) projected with the real line, with it removed, and with it removed then estimated, the whole season at once (fitted on 2024 only, a harder case than a few missing games):

| Line | Average gap from the real-line projection | Average lean | Off by more than 3 points |
|---|---|---|---|
| Removed (before) | 1.60 | +1.55 | 18% |
| Estimated | 0.24 | +0.05 | 0% |

The estimate's own error per team-game: implied score 1.85 points, spread 2.72, total 2.60.

## Trade-offs accepted
An estimate does not know about late injuries or weather the way a real line does, so a game whose line is posted late is slightly less sharp until it is; reading ESPN's odds (option B) stays possible later.

Related: [ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md) · [ADR-060](ADR-060-P4-Machine-Learning-Stats-Then-Score.md) · [ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
