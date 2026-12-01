---
title: "ADR-081: Model 2.0.0 goes live in shadow mode, with minimal screen changes and an owner preview"
date: 2026-11-30
tags: [adr, model, live, ui, p4]
status: accepted
---
# ADR-081: Model 2.0.0 goes live in shadow mode, with minimal screen changes and an owner preview

## Context
P4 step 10 makes the ML model project live: stored trainings ([ADR-073](ADR-073-P4-Model-Trainings-In-The-Database.md)), the Tuesday retrain and its gate ([ADR-076](ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md)), late injuries ([ADR-074](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md)), the chance he plays in win probability and start-if-active advice ([ADR-068](ADR-068-P4-Questionable-Players-Projected-If-Playing.md), [ADR-075](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md)), and ESPN's news line ([ADR-069](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md)). Today projections are computed hourly per league with 1.0.0's method, stored per scoring setup with `model_version`, frozen at kickoff, and graded per version (backlog M-01). The ship decision is step 11. P6 is the planned UI overhaul. The API sends no email; only the web app does (sign-in links).

## Options considered
**The same example:** Puka Nacua, Questionable, limited Friday: 2.0.0 says 14.0 if he plays, 64% to play; 1.0.0 says 13.8.

| Part | Options | Chosen |
|---|---|---|
| Before the ship decision | **shadow mode: 2.0.0 computed live beside 1.0.0, frozen and graded, while the screens keep showing 1.0.0**; switch the screens to 2.0.0 in step 10 | **shadow** |
| Screens in step 10 | **minimal, in the existing style: "Q · plays ~64% · Limited Fri", the news line, "start if active, else ..."**; none until P6 | **minimal** |

## Decision
Owner, 2026-11-30:
- **Shadow mode.** From step 10, every projection refresh also computes 2.0.0 for QB, RB, WR and TE (kickers and defenses with 1.0.0's method under the same label, step 12) and stores it as its own `model_version` rows, frozen at kickoff and graded like 1.0.0's. The screens show 1.0.0 until the owner ships 2.0.0 in step 11, which flips `MODEL_VERSION`. Step 11 then has genuine frozen 2026 weeks of both models to compare, beside the backtest.
- **An owner preview.** The owner can view the screens with 2.0.0's rows (a per-user setting, off for everyone else) to check the new information in the browser in steps 9 and 10 and to judge players he knows in step 11; it stays for future model versions.
- **Minimal screens now:** the Questionable badge with the chance he plays and last practice, the news line, and start-if-active advice with its fallback, plainly in today's style; P6 restyles them.
- The training gate's failure email needs the API to send mail: the worker uses the same email service as sign-in when its key is set, and otherwise logs the failure and marks the training row.

## Why
Shadow mode gives the ship decision real evidence and lets nothing change for users until the owner decides. Seeing the new information in the browser is what makes steps 9 and 10 checkable.

## Trade-offs accepted
Each refresh computes two models until step 11 (more work per hour, measured in step 10). The owner preview is a small extra setting to maintain.

Related: [ADR-073](ADR-073-P4-Model-Trainings-In-The-Database.md) · [ADR-074](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md) · [ADR-075](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md) · [ADR-076](ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md) · [ADR-080](ADR-080-P4-Explanations-From-His-Usual-After-Going-Live.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md)
