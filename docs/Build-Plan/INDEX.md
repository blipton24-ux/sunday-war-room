---
title: "Build Plan index"
date: 2026-11-08
tags: [index, build-plan]
---
# Build Plan

## Right now
- [P5 Build Plan](P5-Build-Plan.md): Strategy, in seven parts (**next**)
- [Verification Gaps](Verification-Gaps.md): things built but not yet seen working, and what to check next
- [Improvement Backlog](Improvement-Backlog.md): known gaps and deferred upgrades (model, UI, platform), with evidence and priority

## Phase plans
- [P1 Build Plan](P1-Build-Plan.md): the Sleeper MVP, plus the verification checklist (done; deploy moved to P8)
- [P2 Build Plan](P2-Build-Plan.md): waivers, trades, live game day (done)
- [P3 Build Plan](P3-Build-Plan.md): the ESPN adapter (merged; real-league checks still open)
- [P6 Build Plan](P6-Build-Plan.md): the UI/UX overhaul, one loop per screen (closed 2026-12-28)
- [P4 Build Plan](P4-Build-Plan.md): the machine-learning projection model: predict the stats with XGBoost, then score them (done, 2.1.0 live)
- [Phases outline](P2-P8-Outline.md): every phase from P2 to P8 in a few lines, and what must be decided first for P5, P7 and P8
- [CI](CI.md): what the GitHub Actions workflow checks and how to run each check locally

## Model reports (written by scripts, numbers never edited by hand)
**The ones that decided something:**
- [ML Evaluation Report](ML-Evaluation-Report.md): the machine-learning model against 1.0.0 in points on 2022-2025, with the ship rule
- [Ship Report 2026](Ship-Report-2026.md): the one look at 2026 weeks 1-14 before 2.0.0 went live
- [Ship Report K and DEF](Ship-Report-K-DEF.md): kickers and defenses, the last piece of 2.1.0
- [ROS Evaluation Report](ROS-Evaluation-Report.md): rest-of-season projections against a plain average, by position

**Supporting:**
- [Ranges Report 2.1.0](Ranges-Report-2.1.0.md): do the 80% ranges hold 80%? The ranges in use today
- [Playoff Odds Replay](Playoff-Odds-Report.md): are the playoff and title odds better than simple guesses? The gate and its results
- [Ranges Report](Ranges-Report.md): the same for 2.0.0, replaced by the one above
- [ML Training Report](ML-Training-Report.md): each predicted stat against a simple baseline, season by season
- [Missing Lines Check](Missing-Lines-Check.md): what a missing betting line does and how close the estimate lands
- [Backtest Report](Backtest-Report.md): the 1.0.0 method, now the fallback

Up: [Home](../README.md)
