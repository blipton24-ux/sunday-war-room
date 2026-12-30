---
title: "ADR-121: Home design: gauges, ordered list, no week switcher"
date: 2026-12-17
tags: [adr, design, p6, home]
status: accepted
---
# ADR-121: Home design: gauges, ordered list, no week switcher

> Amended 2026-12-29 by [ADR-179](ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md): the third dial shows the odds in place of the record, which moves to the small text beneath (built 2026-12-29).

## Context
Step 3 (Design) of the Home loop. The owner compared six layouts (three with rings, three without, `mockups/p6-home.html`), chose R1 (rings, then one list), and refined it over several rounds: four ring looks (`mockups/p6-home-rings.html`), then the final page (`mockups/p6-home-final.html`).

## Options considered
| Choice | Options shown, on the same example (Sunday 11:05 am, Week 9, two leagues) | Picked |
|---|---|---|
| Layout | R1 rings + one list; R2 one card per league; R3 Volt call card first; N1 plain list; N2 briefing headline; N3 league tabs | R1 |
| Ring look | L1 segments that count (slots, teams, games); L2 nested activity dial; L3 rings with verdict words; L4 half-circle gauges | L4 gauges with L1's plain labels |
| Week switcher on Home | A none, Home is always the current week; B keep it as in the step 1 shell | A |
| Other leagues on the phone | A by urgency; B always at the top; C always at the bottom | A |

## Decision
- **Gauges**: three half-circle dials under a small label naming the league ("Fixture League"):
  - Lineup "7/9", caption "2 swaps to make" (amber), or "9/9" and "all set" (green);
  - Strength "2nd", caption "rest of season";
  - Playoffs "6–3", caption "top 6 make it", with a tick at the playoff cut.
- **One swap card**: "2 swaps · +29.4 pts" with each swap, "locks 1:00 pm" on the swap it affects, and "Fix my lineup" inside the card. Injuries show their deadline ("11:30 am").
- **Sections**: Before kickoff, Improve your team (waivers, trades) above News on your players, Last week. A quiet day shows the "You're set for Week 10" card under the gauges.
- **Order follows the day**: on Sunday the lineup comes first; on Monday and Tuesday last week and Improve your team come first.
- **Other leagues**: a row saying what is waiting ("Office League · Andrews is questionable · 11:30 am"), placed after Before kickoff when it has a deadline today, otherwise at the bottom.
- **Header**: the title "Home" alone, with no status line and no week switcher. Lineup and Matchup keep theirs.
- **Desktop**: the title across the top. Left column: gauges, Before kickoff, Improve your team. Right column: Other leagues, News, Last week. The two columns start level.

## Why
- The gauges read in one glance; the tick shows how far above the playoff cut the team sits.
- A to-do list only makes sense for the current week; the recap covers last week.
- Anything with a deadline sits near the top, whichever league it is in.
- The owner's calls (2026-12-17).

## Trade-offs accepted
- The Lineup gauge counts starting slots (7 of 9) rather than the share of points in ADR-120: it is simpler to read.
- Home differs from the step 1 shell (no week switcher).
- The Playoffs gauge shows the record until the season simulation exists.

Related: [Home screen spec](../Specs/Home-Screen.md) · [ADR-118](ADR-118-P6-Home-Is-An-Attention-List.md) · [ADR-119](ADR-119-P6-Home-Contents.md) · [ADR-120](ADR-120-P6-Home-Rings.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [Decisions index](INDEX.md)
