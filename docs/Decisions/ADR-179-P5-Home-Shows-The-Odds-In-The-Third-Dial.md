---
title: "ADR-179: Home shows the odds in the third dial"
date: 2026-12-29
tags: [adr, design, strategy, p5]
status: accepted
---
# ADR-179: Home shows the odds in the third dial

> Amended 2026-12-29: winning the title shows "Champion" with the trophy, not "over 99%" (see below).

## Context
The playoff odds passed their accuracy gate, and Home shows playoff odds until the playoffs, then title odds ([ADR-178](ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md)). What that looks like on Home was still open, for every state from before the season to knocked out.

## Options considered
All three are drawn in `mockups/p5-home-odds.html`, in nine states, with made-up data. On the same example, mid-season with a 5-4 record and a 58% chance:

| Option | What Home shows | Upside | Downside |
|---|---|---|---|
| **A. The third dial shows the odds** | "58%" where the record was, "record 5-4" in small text beneath | Simplest; matches the other dials; lineup fixes stay near the top | The change to title odds is easy to miss |
| B. A separate odds row | Two dials, then a wide row with a larger ring and a sentence | More room to say what the number means | Takes more height |
| C. A card on top | A big number and ten blocks, above the dials | Hardest to miss | Pushes lineup fixes down |

## Decision
Option A. Asked "A, B or C?" on 2026-12-28, the owner answered "A" (received by 2026-12-29). Built 2026-12-29.

- The third dial shows the odds, with the record in small text beneath.
- Its label is **Playoff odds**, changing to **Title odds** with a small trophy in the playoffs.

| State | In the dial (as drawn in the mockup) |
|---|---|
| Before the season | A percentage on a dashed arc, "0-0, too early" |
| Regular season | The percentage, the record beneath |
| Nearly safe or nearly out | "over 99%" or "under 1%" ([ADR-177](ADR-177-P5-How-The-Season-Simulation-Works.md)) |
| In the playoffs | Title odds, with the trophy |
| Knocked out, or missed the playoffs | "Out" |
| Unsupported league | The record, labelled "Playoffs", with a line saying the format isn't supported yet |
| Not calculated yet | A dash, "not ready yet" |

When a team is knocked out or has missed, **swaps and waivers stay on Home**. The owner was told this and raised no objection.

## Amendment, 2026-12-29: Champion
Asked "Should the dial say 'Champion' when you win the title?", the owner answered yes. When the team has won the title, the dial says **Champion** with the trophy instead of "over 99%". Not drawn in the mockup.

## Why
The reasons given when A was recommended: it is the simplest, it matches the existing dials, and it keeps lineup fixes near the top.

## Trade-offs accepted
The change from playoff odds to title odds is easy to miss. The owner was told.

Related: [Playoff Odds spec](../Specs/Playoff-Odds.md) · [Home screen spec](../Specs/Home-Screen.md) · [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-120](ADR-120-P6-Home-Rings.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [Decisions index](INDEX.md)
