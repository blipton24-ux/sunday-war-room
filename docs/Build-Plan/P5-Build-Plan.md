---
title: "P5 Build Plan"
date: 2026-12-28
tags: [build-plan, strategy]
---
# P5 Build Plan: Strategy

## Goal
Answer "how do I win this season?". Scope and order: [ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md).

## Status
2026-12-28: the floating glass tab bar ([ADR-172](../Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md)) is **built, reviewed and tested 2026-12-28, both small fixes done and retested; merged 2026-12-28 by the glass tab bar's pull request; not deployed anywhere, and not yet in the local live app; no real iPhone yet, so V-81 to V-86 stay open**. None of the seven parts is built. Next: Shape of part 1 (playoff odds).

## Steps
Each part is its own run of [the loop](../Process.md).

- [ ] 1. **Playoff odds**: a season simulation, title odds, Home's third gauge ([ADR-120](../Decisions/ADR-120-P6-Home-Rings.md))
- [ ] 2. **Strategy screen** ([ADR-169](../Decisions/ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md))
- [ ] 3. **Trades**
- [ ] 4. **Season-long waivers**
- [ ] 5. **Move builder**: a trade and a pickup together
- [ ] 6. **Tendencies and track record**
- [ ] 7. **Ask**: the AI chat, a button on every screen ([ADR-170](../Decisions/ADR-170-P5-Ask-Button-On-Every-Screen.md))

Alongside part 1, its own small loop run:
- [x] **Floating glass tab bar** ([ADR-172](../Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md), `mockups/p5-tab-bar.html` direction A): **reviewed, tested and merged** 2026-12-28; not deployed. Ships first with today's four buttons; Strategy and Ask appear when they work. Glass on the bar and Ask only, with a solid fallback. Real phone checks open (V-81 to V-86).

## Verification
- The bar: the checks in [Verification Gaps](Verification-Gaps.md) (V-81 to V-86).
- Each part adds its own checks in its Shape.

Related: [Features by Phase](../Specs/Features-by-Phase.md) · [ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md) · [ADR-169](../Decisions/ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md) · [Build Plan index](INDEX.md)
