---
title: "P5 Build Plan"
date: 2026-12-28
tags: [build-plan, strategy]
---
# P5 Build Plan: Strategy

## Goal
Answer "how do I win this season?". Scope and order: [ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md).

## Status
2026-12-28: the floating glass tab bar ([ADR-172](../Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md)) was **built, reviewed, tested and merged** (PR #17); in the local live app 2026-12-29 (with PR #18); not deployed publicly; no real iPhone yet, so V-81 to V-86 stay open. 2026-12-29: part 1 (playoff odds) is **built, tested and reviewed (fourth review: ship), and approved to ship**. Home's design: [ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md). The other parts are not built.

## Steps
Each part is its own run of [the loop](../Process.md).

- [ ] 1. **Playoff odds**: season simulation, title odds, Home's third gauge ([ADR-120](../Decisions/ADR-120-P6-Home-Rings.md), [ADR-171](../Decisions/ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md)) **Built and tested; the accuracy gate passed** (2026-12-28): [Playoff Odds spec](../Specs/Playoff-Odds.md), [ADR-177](../Decisions/ADR-177-P5-How-The-Season-Simulation-Works.md). All saved leagues are already in their playoffs, so proof comes from replays.
  - [x] 1.1 Save the whole schedule and the league's rules (built)
  - [x] 1.2 The simulator (built)
  - [x] 1.3 Injury rates measured again, without healthy benchings (built)
  - [x] 1.4 Prove it: the gate passed, with a modest edge (about 6% lower error than coin flips), near a coin flip in week 1; future injuries made no measurable accuracy difference. Report: [Playoff Odds Replay](Playoff-Odds-Report.md)
  - [x] 1.5 Save and serve the odds (under 5 seconds a league) (built, tested and reviewed)
  - [x] 1.6 During the playoffs: read the real bracket (built, tested and reviewed)
  - [x] 1.7 Home's ring: design done, the odds in the third dial ([ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md), `mockups/p5-home-odds.html`); built, tested and reviewed
  - **Status 2026-12-29:** two cases where a team could wrongly show "Out" (M-52, M-53) and a failed end-of-season read (one ESPN follower's refused login meant no champion was saved) are fixed. API 1007 passed. A fourth review says ship (M-56 and M-57 are left, low). The live app needs migrations `b7e3a9c15d40` and `c5d18f7a2b93` before the new code.
- [ ] 2. **Strategy screen** ([ADR-169](../Decisions/ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md))
- [ ] 3. **Trades**
- [ ] 4. **Season-long waivers**
- [ ] 5. **Move builder**: a trade and a pickup together
- [ ] 6. **Tendencies and track record**
- [ ] 7. **Ask**: the AI chat, a button on every screen ([ADR-170](../Decisions/ADR-170-P5-Ask-Button-On-Every-Screen.md))

Alongside part 1, its own small loop run:
- [x] **Floating glass tab bar** ([ADR-172](../Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md), `mockups/p5-tab-bar.html` direction A): **reviewed, tested and merged** 2026-12-28; not deployed. Ships first with today's four buttons; Strategy and Ask appear when they work. Glass on the bar and Ask only, with a solid fallback. Real phone checks open (V-81 to V-86).

## Playoff odds: what was decided
- **Playoff odds** consider team strength, future injuries, returns from injury and the remaining schedule. Future injuries use average rates by position ([ADR-174](../Decisions/ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md)); known injuries and return dates stay as they are.
- **Ranking:** moves by playoff odds until fairly safe (about 75%, line still open), then title odds ([ADR-171](../Decisions/ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md)). Home shows playoff odds until the playoffs, then title odds ([ADR-178](../Decisions/ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md)).
- The season simulation is written new, player by player, using ideas from the earlier project and none of its code ([ADR-176](../Decisions/ADR-176-P5-The-Season-Simulation-Is-Written-New.md)). How it works: [ADR-177](../Decisions/ADR-177-P5-How-The-Season-Simulation-Works.md) and the [spec](../Specs/Playoff-Odds.md). Home's look: [ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md).

## Verification
- Playoff odds: replay past weeks and compare predicted with actual playoff rates, which also tests the 75% line. Run it with and without future injuries. With injuries off, compare with the earlier simulator on the same league.
- The bar: the checks in [Verification Gaps](Verification-Gaps.md) (V-81 to V-86).
- Each part adds its own checks in its Shape.

Related: [Features by Phase](../Specs/Features-by-Phase.md) · [ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md) · [ADR-169](../Decisions/ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md) · [Build Plan index](INDEX.md)
