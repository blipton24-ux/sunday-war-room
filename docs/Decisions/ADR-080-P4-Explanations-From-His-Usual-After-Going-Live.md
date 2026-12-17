---
title: "ADR-080: Explanations start from his usual projection, and are built after going live"
date: 2026-11-30
tags: [adr, model, explanations, ui, p4]
status: accepted
---
# ADR-080: Explanations start from his usual projection, and are built after going live

## Context
P4 step 9 explains each projection on the Player screen from the ML model's own per-input contributions (XGBoost `pred_contribs`), grouped into plain categories (his role, team volume, opponent, betting market, injury and depth, history and background) and turned into points under the league's scoring; the factor shape `{name, value, effect, note}` stays. Model 1.0.0's factors start from the player's weighted recent average ("baseline") and add adjustments. XGBoost's contributions start from the model's average prediction for the position. The ML model does not project live in the app until step 10.

## Options considered
**The same example:** Puka Nacua is projected 15.0 this week.

| Part | Options | Chosen |
|---|---|---|
| Starting point | **A his usual: the model's contributions this week minus their average over his recent games, so "usually 13.4; matchup +1.1, Vegas +0.6, teammates -0.3, role +0.2"**; B an average player at his position: "average receiver 8.2; role +5.1, history +1.0, ..." | **A** |
| Order | keep step 9 before step 10, with a temporary preview mode; **swap: step 10 (going live) first, then explanations on the live projections** | **swap** |

## Decision
Owner, 2026-11-30:
- Explanations start from **his usual projection**: the model's average prediction over his recent games. Each category's effect is its contribution this week minus its average contribution over those games, carried through volume times rate and the league's scoring into points; whatever the multiplication leaves over, and categories under 0.3 points, show as "other", so the factors always add up to the projection.
- **Step 10 comes before step 9.** Explanations are computed in the live weekly compute from the start and checked in the browser on the owner's real league.

## Why
"Why is he higher or lower than usual this week?" is the start/sit question, and it keeps the meaning of today's screen; starting from an average player makes the role bar dominate every star week after week. Building on live projections avoids a throwaway preview and makes the browser check real.

## Trade-offs accepted
A player with no recent games (a rookie in week 1) has no usual projection; his explanation starts from the average player at his position, labeled as such. Step 9 waits for step 10.

**Refined by [ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md) (2026-12-01):** the screen shows the total against his usual in points and each reason as a direction with one real fact, not points per category; his usual is his last 5 games.

Related: [ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md) · [ADR-060](ADR-060-P4-Machine-Learning-Stats-Then-Score.md) · [ADR-064](ADR-064-P4-Spread-Aware-Scoring-Of-Predicted-Stats.md) · [ADR-073](ADR-073-P4-Model-Trainings-In-The-Database.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md)
