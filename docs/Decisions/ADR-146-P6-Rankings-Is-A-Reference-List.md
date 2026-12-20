---
title: "ADR-146: Rankings is a reference list that opens on rest of season"
date: 2026-12-20
tags: [adr, p6, ui, rankings]
status: accepted
---
# ADR-146: Rankings is a reference list that opens on rest of season

## Context
Home, Lineup, Matchup and Waivers each lead with one call: the thing to do now ([ADR-118](ADR-118-P6-Home-Is-An-Attention-List.md), [ADR-123](ADR-123-P6-Lineup-Leads-With-The-Call.md), [ADR-140](ADR-140-P6-Waivers-Leads-With-One-Call.md)). Rankings lists every projected player in the league (about 750 in a 12-team league), and the P6 redesign had to settle whether it gets a call too, and which of its two views it opens on.

## Options considered
**The same example:** a 12-team half-PPR league, week 15; Jahmyr Gibbs is first with value 100 (+11.7 points a week over the last starting RB, 22.8 a week).

| Option | What the screen opens on | Upside | Downside |
|---|---|---|---|
| **A. List only, rest of season** | Gibbs 100, then the rest, ranked by value | A quick lookup; one job per screen | No suggestion of what to do |
| B. A call card first | "Your most valuable player to trade: Gibbs, 100", then the list | Matches the other screens | Takes over the Trades screen's job before it is designed; a card for something done elsewhere ([ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md)) |
| C. List only, this week | Gibbs 22.8 projected, then the rest | Same as Lineup and Waivers' first view | Repeats those screens; the long view is what rankings are for |

## Decision
Owner, 2026-12-20: **A**. Rankings opens straight on the list, ranked by rest of season, with no call card. The This week view stays one tap away.

## Why
Rankings answers "how good is he compared with everyone else?", which needs the whole list and no advice on top. What to do about it belongs to Waivers and Trades. Rest of season is the value that compares positions on one scale (ADR-090); this week's projection is already on Lineup and Waivers.

## Trade-offs accepted
Rankings is the one main screen without a call. Waivers opens on This week while Rankings opens on Rest of season.

Related: [Rankings screen](../Specs/Rankings-Screen.md) · [ADR-090](ADR-090-P4-Rankings-Screen.md) · [ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md) · [ADR-147](ADR-147-P6-Rankings-Owner-Filter.md) · [ADR-148](ADR-148-P6-Rankings-Search.md) · [Decisions index](INDEX.md)
