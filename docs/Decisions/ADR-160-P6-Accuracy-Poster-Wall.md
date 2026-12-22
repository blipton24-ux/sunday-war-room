---
title: "ADR-160: Accuracy as a wall of posters, lineup calls first"
date: 2026-12-21
tags: [adr, p6, ui, accuracy, design]
status: accepted
---
# ADR-160: Accuracy as a wall of posters, lineup calls first

## Context
The shape review settled what Accuracy measures (ADR-155 to ADR-159) and drew it as plain rows: the projection miss on top, the lineup-call record below, then a list of weeks and a list of positions. In the design rounds (loop step 3) the owner compared a calm season line, a scrolling reel and a wall of posters, in `mockups/p6-accuracy.html`, `mockups/p6-accuracy-r2.html` and `mockups/p6-accuracy-final.html`. The screen also has to work in every week of a season, from before week 1 to the last game, and read like a season in review.

## Options considered
| Option | What happens, on the same example (full PPR league, week 15) | Upside | Downside |
|---|---|---|---|
| **A. Plain rows (the shape review layout)** | "Missed by 5.2 a player", then "12 of 15 right", then 15 week rows and 6 position rows | Calm, like every other screen | Reads like a report; the record that matters most sits below a number people don't feel |
| **B1. A reel** | One full-screen card at a time, swiped like a story | Playful | Hides most of it behind swipes; poor on desktop |
| **B2. A poster wall** | Four colored posters: "Our lineup calls 12–3", "Best call so far", "Our projections beat the simple guess 14–0, 10% closer", "Closer at every position" with bars | Playful and seen at once; works from week 1 | Breaks DESIGN.md's calm rule on one screen |

## Decision
B2 (owner, 2026-12-21), made simpler than the first draft:
- **Four posters, lineup calls first.** This changes ADR-155's order (trust first) and its desktop right column: the calls poster leads on the left and spans two rows; the others sit beside it; the positions poster spans two columns.
- **No tables.** The week list and the position list leave the screen (changes ADR-158's per-week rows and labels); positions become one poster of to-scale bars for the positions we beat the guess at, and the rest are named in words. One line under the posters says which weeks were worked out afterwards.
- **Every call stays one tap away**: "See all 15 calls" opens the only list on the screen, newest first, right and wrong, saved calls marked made or skipped.
- **Works every week.** Before week 1: the calls poster at 0–0 and "We went 4 for 4 on past seasons" (2022 to 2025 against the simple guess). Week 1: the share of players inside the range we gave ("3 in 4") in place of the guess. From week 2: the full wall. After the season the title becomes "Your season in review" and "Best call so far" becomes "Call of the year".
- **Voice: confident but honest.** The headline is the win: "10% closer this season than guessing each player's average"; the plain miss stays in small print ("off by 5.2 points a player, the guess by 5.3"). Losing records change the words ("Our projections against the simple guess", "4% further off", "Making every one would have cost 21 points. Go with your gut for now.").
- **The week moves off the title** into the posters ("Week 15 so far", "Week 15: Warren over McConkey +8").

## Why
- The lineup calls are what a manager acts on; a record like 12–3 is felt, a 5.2-point miss is not.
- A season in review needs to look like one, and it must be true in week 1 as well as week 17.
- The tables repeated the posters' numbers in a harder form.

## Trade-offs accepted
- **An exception to DESIGN.md, on this screen only:** position colors fill whole posters, a faint oversized logo arrow sits behind the words, and the screen has its own entrance motion (big numbers pop, stamps land one after another, bars grow, arrows drive in), all still under `prefers-reduced-motion`. Recorded in DESIGN.md.
- Ink text on every poster in both themes, so the posters do not change with dark mode.
- Late scratches: a player who was Questionable or better and then did not play counts as locked in the replay, so no call can lean on news nobody had (found while building: one week-6 call in the example league relied on it). The example league's record is 12–3, not the mockup's 13–2.
- Weeks and positions as rows are gone; the model reports keep the per-week detail.

## Result
Built 2026-12-21 on `p6-accuracy`: `web/src/components/accuracy.tsx`, wording and choices in `web/src/lib/accuracy.ts` (unit tested), `GET /api/v1/leagues/{id}/accuracy` reshaped to calls, guess and range. On a copy of the real database, the three connected leagues read 12–3 (+105), 8–5 (+9) and 4–6 (−10, one still to play); the projections beat the guess in all 14 finished weeks in each league (9 to 10% closer).

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-155](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-158](ADR-158-P6-Accuracy-Weeks-And-Model-Version.md) · [ADR-159](ADR-159-P6-Accuracy-For-New-Leagues.md) · `DESIGN.md` (repo root) · [Decisions index](INDEX.md)
