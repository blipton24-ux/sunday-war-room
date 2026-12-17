---
title: "ADR-129: On Matchup the score strip grows into the scoreboard"
date: 2026-12-17
tags: [adr, matchup, p6]
status: accepted
---
# ADR-129: On Matchup the score strip grows into the scoreboard

## Context
The score strip on top of every screen (ADR-112) already shows both scores, LIVE or PROJ and the win chance at about 19 px. Matchup then drew its own scoreboard card under it: both teams, the scores at about 42 px, "proj" under each, a blue and pink split bar and a "Projected to win" ring. The same two scores appeared twice on one screen (backlog U-21), and on a 390 px phone the first player row sat below the middle.

## Options considered
| Option | What happens, on the same example (Week 14, 2:40 pm, you 84.2 vs Riverside 71.0, 61%) | Upside | Downside |
|---|---|---|---|
| **A Drop the card** | Rows start under the title; team names as column headings; scores only in the slim strip | Shortest page | The score is never big |
| **B Slim header with a Home-style gauge** | Teams, records, "proj" lines and a 61% gauge in one band; scores only in the strip | Who vs who and the chance at a glance | Still a second scoreboard-like block |
| **C Keep the big card** | 84.2 and 71.0 large under the strip | Readable in sunlight | Every score twice; rows pushed down |
| **D The strip grows** (owner's proposal) | On Matchup the strip itself opens into the scoreboard: avatars, names, records, 84.2 and 71.0 large, "proj 124.6 / proj 118.2", the Volt split bar with 61%; scrolling shrinks it back to the slim strip, pinned | One scoreboard, big when you land, always in view while scrolling | A second mode for the strip to build and test |
| **E Hide the strip on Matchup** (owner's proposal) | Matchup has its own top with big scores and a win gauge | The gauge from Home | The score scrolls away; Matchup's top differs from every other tab |

## Decision
**D.** On Matchup the strip grows into the full scoreboard and shrinks back to the slim strip, pinned, when the rows scroll under it.
- Grown: each team's avatar (or initials in `text` on `raised`), name and record; both scores large; "proj" under each; the split bar, Volt for the user's share and `line` grey for the opponent's; the win chance.
- Before kickoff the large numbers are the projected totals with PROJ (as in ADR-112).
- A finished week: FINAL, both scores, and "Won by 68.4" (or "Lost by 12.1", "Tied") where the win chance was; no separate result line.
- The page's scoreboard card (`MatchupBoard`), its ring and the blue and pink team colors (`MY_COLOR`, `OPP_COLOR`) are removed. No Home-style win gauge on Matchup.

## Why
- The owner's call (2026-12-17): the score should be shown once, either by growing the strip or by dropping it; growing keeps the live score pinned while scrolling the rows on Sunday.
- One scoreboard part across the app instead of two; Volt for "ours" and grey for theirs is what DESIGN.md already says for the win bar.

## Trade-offs accepted
This amends ADR-112 for Matchup only: the strip gets a grown mode there. Under reduced motion it changes size without animating (ADR-105). The opponent has no color of its own.

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
