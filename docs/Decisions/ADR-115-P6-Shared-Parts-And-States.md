---
title: "ADR-115: Shared parts and screen states"
date: 2026-12-17
tags: [adr, design, p6, accessibility]
status: accepted
---
# ADR-115: Shared parts and screen states

> Amended 2026-12-24 by [ADR-166](ADR-166-P6-Phone-More-Sheet.md): on the phone the league switcher is inside the More sheet (recent leagues, then All leagues with search), and its rows carry the league's initials, last sync and SIGN IN, with no status dot.

## Context
Step 1d's shared parts were drawn once on one sheet (`mockups/p6-shared-parts.html`, `screenshots/p6-shared-parts-*.png`) so every screen loop reuses them. The owner approved them for now and may revise them in later screen loops.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Approve the sheet as the standard** | Every screen's buttons, inputs, loading and error look like the sheet | One look everywhere; screen loops go faster | Changes later touch many screens |
| Design parts per screen | Each screen loop draws its own | Freedom per screen | Drift between screens |

## Decision
These are the standard, open to change in a screen loop (a change there updates DESIGN.md and this sheet):
- **Buttons:** one Volt primary per screen; secondary (surface, 1.5 px line); text link for small actions ("Swap it in Sleeper ↗"); pressed 6% darker, 2 px focus ring, disabled on the raised color; at least 44 px tall.
- **Inputs:** label above, 46 px, typed text, placeholder and autofill in the theme's colors in both themes (fixes U-14), error message under the field in the SIT red.
- **Loading:** grey blocks in the content's shape, pulsing only without reduce-motion.
- **Empty:** one sentence and one action (for example "No moves worth making" with "See waiver ideas"); a bye week shows the projected total alone in the score strip.
- **Error, stale, offline:** a banner with what failed and Retry while the last data stays; "As of 10:42 am" when data is old; an offline banner ([ADR-099](ADR-099-P6-Shared-Screen-States.md), [ADR-100](ADR-100-P6-Offline-Keeps-Data-While-Open.md)); "Reconnect ESPN" when cookies expire.
- **Unscored rules (U-03):** one muted line under the projection, "2 of your league's scoring rules aren't counted (…)", with a "Which ones" link.
- **League switcher (P-22):** each league with a status dot and last sync; a SIGN IN tag on a league whose sign-in expired.

## Why
- The owner's call: approved for now.
- Most parts follow decisions already made (ADR-099, ADR-100, ADR-105).

## Trade-offs accepted
Moves U-14, U-03 and P-22 to designed; they are built with the shell in the step 1 build.

Related: [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-113](ADR-113-P6-Team-Color-Chips.md) · [ADR-114](ADR-114-P6-Number-Sheet-Short-And-Plain.md) · [Decisions index](INDEX.md)
