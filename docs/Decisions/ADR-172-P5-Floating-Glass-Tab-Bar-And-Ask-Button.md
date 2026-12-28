---
title: "ADR-172: The phone's tab bar floats as a glass pill, with Ask beside it"
date: 2026-12-28
tags: [adr, design, navigation, p5]
status: accepted
---
# ADR-172: The phone's tab bar floats as a glass pill, with Ask beside it

## Context
The owner asked for a floating glass tab bar, as several iPhone apps now have, so the app looks current. The bar was a solid strip, and Ask ([ADR-170](ADR-170-P5-Ask-Button-On-Every-Screen.md)) had no look or position yet.

## Options considered
All shown in `mockups/p5-tab-bar.html`.

| Option | What happens on a phone screen of player rows | Upside | Downside |
|---|---|---|---|
| Today's solid strip | Rows end above the bar | Nothing to build; simplest to read | Not the look asked for |
| **A. Glass pill, Ask beside it** | A floating pill, with a separate round button to its right | Ask is clearly not a tab | Content shows behind the bar, so contrast needs checking |
| B. Bar shrinks on scroll, Ask above | The bar gets smaller as you scroll | More room while reading | Ask covered the points in rows |
| C. Ask inside the bar | One pill holds everything | One object | Ask read as a sixth tab |

## Decision
Option A, chosen by the owner on 2026-12-28.
- The phone's tab bar **floats as a glass pill**, and **Ask is a separate round glass button to its right**.
- Ask is **glass, not Volt**: with both Volt, two tabs looked selected. Volt in the bar means "you are here".
- Glass is allowed on **the floating bar and Ask only**. Cards, headers and sheets stay flat. This is an exception to the flat look of [ADR-107](ADR-107-P6-Brand-Color-Volt.md) to [ADR-110](ADR-110-P6-Shapes-Spacing-And-Motion.md).
- **Solid fallback** when blur is not supported, or the user asks for reduced transparency or more contrast.
- **Rollout:** the bar ships first with today's four buttons (Home, Lineup, Matchup, More). Strategy and Ask appear when they work.

2026-12-28: built, reviewed and tested 2026-12-28, both small fixes done and retested; merged 2026-12-28 by the glass tab bar's pull request; not deployed anywhere, and not yet in the local live app; no real iPhone yet, so V-81 to V-86 stay open.

## Why
- Ask stays one tap from any screen without reading as a tab.
- Keeping glass to two controls leaves numbers on flat surfaces.

## Trade-offs accepted
- A web app can blur and tint what is behind the bar, but cannot bend light as Apple's native glass does.
- Not yet checked on a real iPhone: V-81 to V-86 in [Verification Gaps](../Build-Plan/Verification-Gaps.md).

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-169](ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md) · [Decisions index](INDEX.md)
