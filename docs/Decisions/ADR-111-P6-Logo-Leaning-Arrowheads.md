---
title: "ADR-111: The logo is leaning arrowheads on a Volt tile"
date: 2026-12-17
tags: [adr, design, brand, p6]
status: accepted
---
# ADR-111: The logo is leaning arrowheads on a Volt tile

## Context
No Huddle needed a mark that reads at 16 px (browser tab, notification) and at 1024 px (app icon), in the Volt brand ([ADR-107](ADR-107-P6-Brand-Color-Volt.md)). In a no-huddle offense the play is called at the line and run at once; the app's job is fast, sure calls. Ten directions were shown on the app icon, the 16 px tab and the header, light and dark (`mockups/p6-logo-round1.html`); five went to a second round with refined and colour-swapped versions (`p6-logo-round2.html`); then chevrons against the huddle idea (`p6-logo-round3.html`), six chevron shapes (`p6-logo-round4.html`), eight refinements of the leaning shape (`p6-logo-round5.html`) and a final side-by-side (`p6-logo-final.html`, `screenshots/p6-logo-final.png`).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **3c: heavy leaning arrowheads, 14°, Volt tile** | The Week 15 notification "Start Shakir, sit Coker" shows two thick ink arrowheads leaning forward on Volt | Clear at 16 px; the lean reads as speed and sets it apart from a media fast-forward icon | Close in idea to other "forward" marks |
| 3g: same, 10° lean | Same notification, a calmer mark | Composed | At 10° it reads close to a plain fast-forward |
| Upright solid arrowheads | Same, upright | Simple | Looks like a media button |
| Breaking the huddle (dots, ring) | A ring or dots with one leaving | Tells the name's story | Turns to specks at 16 px |
| NH monogram, wristband, X and O | Letters or a play grid | Literal | Mush at 16 px, or generic |

## Decision
The logo is **two heavy arrowheads leaning forward 14°, ink `#12140F` on a Volt `#C8F031` tile** (version 3c). Master files in `design/logo/`: `no-huddle-icon.svg` (rounded tile), `no-huddle-icon-square.svg` (full-bleed for app stores and maskable icons, which round their own corners), `no-huddle-mark-ink.svg` and `no-huddle-mark-volt.svg` (the mark alone, for light and dark grounds). The wordmark "No Huddle" stays upright Schibsted Grotesk 800 beside it ([ADR-109](ADR-109-P6-Fonts-Schibsted-Grotesk-And-Source-Sans-3.md)).

## Why
- The owner picked it after five rounds; among the final two it is the one whose lean clearly reads as motion.
- It is the clearest of all candidates at 16 and 20 px, where an icon is seen most.
- The leaning mark beside the upright name: the mark moves, the name stays steady.

## Trade-offs accepted
Forward chevrons are a common idea, so the name, not the mark alone, carries the brand; trademark checks cover both (backlog P-30). The PNG icon sizes and the favicon are generated from the SVG masters when the app's look is built (step 1d), replacing the Sunday War Room logo from [ADR-033](ADR-033-Name-Sunday-War-Room.md).

Related: [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-106](ADR-106-P6-Name-No-Huddle.md) · [ADR-107](ADR-107-P6-Brand-Color-Volt.md) · [Decisions index](INDEX.md)
