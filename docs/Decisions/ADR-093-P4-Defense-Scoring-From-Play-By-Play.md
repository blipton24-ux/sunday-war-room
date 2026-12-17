---
title: "ADR-093: Defense touchdowns by kind and ESPN's points allowed, from play-by-play"
date: 2026-12-16
tags: [adr, p4, scoring, defense, espn]
status: accepted
---
# ADR-093: Defense touchdowns by kind and ESPN's points allowed, from play-by-play

## Context
Backlog M-40: after yards allowed came in ([ADR-088](ADR-088-P4-Kickers-And-Defenses-2-1-0.md)), the owner's two ESPN leagues' defense points matched ESPN in 272 of 293 games, weeks 1-14. The play-by-play showed three causes:

| Cause | Games | Example |
|---|---|---|
| nflverse's `def_tds` leaves out fumble-return touchdowns | 8 | NE week 2: a strip-sack returned for a touchdown, 6 points missing |
| ESPN leaves out of points allowed what the opponent's defense scored against the offense | 10 | LA week 3: 30 allowed, one a pick-six; ESPN counts 24 (the 0 tier, not -1) |
| A sack no player was credited with | 1 | KC week 1: ESPN counts it; PIT week 12: ESPN doesn't |

nflverse also gives only two touchdown totals, so a league paying kinds differently (6 for an interception return, 4 for a fumble return) could not be scored (the "touchdown mix" note on Settings).

## Options considered
- **A. Every defense and return touchdown from play-by-play, by kind** (interception, fumble return, blocked kick, kick return, punt return), each scored with its own ESPN rule. Fixes the 8 games and the touchdown-mix limitation.
- **B. Add fumble-return touchdowns to the existing total.** Fixes the 8 games only.

## Decision
Owner, 2026-12-16: A, plus ESPN's points allowed for ESPN leagues.
- `defense_counts` (`app/sources/nflverse.py`) adds the touchdowns by kind (`return_touchdowns`), `opp_def_tds` and `opp_safeties` (what the opponent's defense scored on runs and passes), and `pbp_counts` = 1 to mark a game that has them.
- Scoring (`from_pbp` in `app/model/scoring.py`) uses those counts for a game that has them, and the predicted totals for a projection. When a league pays kinds differently, a projection's total is split by each kind's 2016-2025 share (interceptions 58%, fumble returns 35%, blocked kicks 7%; kick returns 46%, punt returns 54%).
- ESPN points allowed = points allowed - 6 per touchdown and - 2 per safety the opponent's defense scored against the offense. A return against the kicking or punting team still counts as allowed (D/ST covers it: TB week 3, a punt return, confirms). Sleeper's points allowed is unchanged: its stored points for those weeks could not be checked.
- ESPN lists a D/ST value per touchdown kind beside the base value; `fold_touchdown_overrides` folds them into the group when scoring, so a touchdown is never counted twice. Stored rules, and so `scoring_key`, are unchanged.
- Sacks stay nflverse's total: play-by-play fixes KC week 1 and breaks PIT week 12.

## Why
Grading and the Accuracy page now score a past defense game as ESPN does: 290 of 293 games exact.

## Trade-offs accepted
Three games stay 1 point off: KC week 1 (the uncredited sack) and CHI week 12 and KC week 14 (yards-allowed tier; ESPN's yards differ in a way the data does not show). The defense model still predicts nflverse's touchdown total, which leaves out fumble returns, so a defense projection is slightly low on touchdowns until the model's target is changed (backlog M-43).

Related: [ADR-088](ADR-088-P4-Kickers-And-Defenses-2-1-0.md) · [ADR-053](ADR-053-ESPN-Client-Own-Code.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
