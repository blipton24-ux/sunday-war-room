---
title: "ADR-084: Explanations show the total against his usual, then each reason as a direction with one real fact"
date: 2026-12-01
tags: [adr, model, explanations, ui, p4]
status: accepted
---
# ADR-084: Explanations show the total against his usual, then each reason as a direction with one real fact

## Context
[ADR-080](ADR-080-P4-Explanations-From-His-Usual-After-Going-Live.md) decided that model 2.0.0's explanations start from **his usual projection** and give each category its effect in points. Planning P4 step 9 (2026-12-01) showed that the points per category are not a measurement. A receiver's points are roughly looks × points per look; when his looks and his matchup both improve, the extra yards on the extra looks belong to both, and any split of that overlap is a convention (one at a time leaves it in "other"; a fair split shares it). Showing "Matchup +1.1" claims a precision the model does not have.

## Options considered
**The same example:** Puka Nacua projected 15.0 this week, usually 13.4.

| Option | On screen | Made-up precision | Says why |
|---|---|---|---|
| Points per category (ADR-080) | Usually 13.4 · Matchup +1.1 · Role +0.5 · Efficiency −0.3 | yes | partly |
| Arrows only | 15.0, up from usually 13.4 · Matchup ↑ · Role ↑ · Efficiency ↓ | none | no |
| **Arrows and one real fact** | **15.0, up from usually 13.4** · ↑↑ Matchup: CHI allows the 3rd-most receiving yards to WRs · ↑ Role: 26% of targets lately (usually 22%) · ↓ Efficiency: catching 61% of targets (usually 68%) | none: every number is a model input | yes |

## Decision
Owner, 2026-12-01, refining ADR-080:
- **The total in points, the reasons without.** "15.0, up from usually 13.4"; then each reason as ↑↑ / ↑ / ↓ / ↓↓, strongest first, with one true sentence comparing an input this week with his usual.
- **Eight categories**, Role and Efficiency apart (looks hold up week to week, what a player does with them usually cools off): Role · Efficiency · Team offense · Matchup · Scoring outlook · Teammates · Injury & depth · History.
- **His usual** = the model on his **last 5 games** (into last season when needed); no games: the position average, labeled.
- **Internally**, a fair split (Shapley values over the eight categories) decides each reason's direction, order and strength; its points are stored for checking, never shown.
- **Strength is relative to his usual** (the owner's idea): hidden under 0.3 points or under 5% of his usual, doubled from 15%. A 1-point swing matters for a 6-point flex and barely for a 22-point star.
- **"Scoring outlook", not "Vegas"** (owner): the implied team score and game total come from betting lines, but on screen they read as the projection's own view of the game ("team projected to score 27").

## Why
The total is what the model really says; the direction of each reason is robust, its exact share is not. A fact from the model's own inputs is true whatever split is used, and answers "why" better than a number.

## Result
Built in P4 step 9 (2026-12-01): `app/model/ml/explain.py` (categories, `pred_contribs`, his usual, the fair split in one batch of 256 runs of the projection pipeline, `strength`, fact wording), filled in the hourly compute by `app/services/shadow.py` (a failure there keeps the projections, without reasons), shown by `insights.explanation` in the opened player row; model 1.0.0's chips unchanged. On the owner's league, week 13: about 1.6 seconds per league compute; about 1.6 reasons a player, 1 in 5 doubled; McConkey "12.9, up from usually 6.9 · ↑↑ Role: 25% of targets lately (usually 13%)"; Puka Nacua (IR) shows only "↓↓ Injury & depth: Listed IR". A fact that moved against its arrow ("scoring 43 a game, usually 31" beside ↓) is not shown; the category's general wording is.

Found on the way: two week-13 games had no betting lines yet, and the model reads a missing line as a large boost (Cousins +5.6, McConkey +3.4); the explanation says "no scoring outlook for this game yet", and the model fix is backlog M-38, done in [ADR-085](ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md) (the explanation now says "(our estimate: no line posted yet)").

## Trade-offs accepted
Strength is a display choice, not a probability. Facts pick the one input that moved most within a category, so a reason driven by many small changes shows its general wording.

Related: [ADR-080](ADR-080-P4-Explanations-From-His-Usual-After-Going-Live.md) · [ADR-060](ADR-060-P4-Machine-Learning-Stats-Then-Score.md) · [ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
