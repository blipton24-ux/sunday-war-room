---
title: "ADR-143: Waivers design: Volt call card, number columns, player sheet on desktop"
date: 2026-12-18
tags: [adr, design, p6, waivers]
status: accepted
---
# ADR-143: Waivers design: Volt call card, number columns, player sheet on desktop

## Context
With the shape decided (ADR-140, ADR-141), the Waivers step needed a look for the call card, the rows and the desktop layout. Three rounds of mockups were compared (`mockups/p6-waivers.html`, `p6-waivers-r2.html`, `p6-waivers-r3.html`), each in a FAAB league and a claim-order league, light and dark.

## Options considered
| Option | The call, on the same example (add Jaydon Blue, drop Tyler Allgeier, +9.3 a week) | Upside | Downside |
|---|---|---|---|
| **V1 Volt card** | Volt card: name and "+9.3 a week" big, then three labelled columns (Bid $26–44 or Your claim 3rd, He scores 14.1, Over last starter +6.2), then "Add on Sleeper" | Matches Home's call; every fact visible | Tallest card |
| **V2 Swap card** | Add and drop on their own lines, the bid in a footer | Clearest drop | Taller still; dropped after round 1 |
| **V3 Claim ticket** | A ticket with the bid big on a Volt stub | The bid first; shorter | "Over last starter" left off; looks unlike Home |

Desktop: the call card on the right (round 2), or the call card on the left above the lists with the player sheet on the right (round 3).

## Decision
V1, and the round 3 desktop:
- **The call**: a Volt card with "Best add" and the status ("Free agent, add now" or "On waivers until Wed 9:00 am"), the player, "RB, Dallas. Drop Tyler Allgeier.", the gain a week, three labelled columns (the bid in a FAAB league or the claim place otherwise, what he scores, points over the last starter), and a button that opens the league's app: "Add on Sleeper" for a free agent, "Claim on ESPN" for a player on waivers.
- **Rules line** under the title in a sentence ("$74 of $100 left to bid. Claims run Wednesday at 9:00 am."), replacing the P2 rules card.
- **Rows**: two lists, "Improve your lineup" and "Upgrade your bench", each with one header naming the number columns (Scores, Adds). A row is the name and position, then one sentence ("Drop Kendrick Bourne, bid $8–14" or "Replaces Cade Otton (2.1), add now").
- **Tapping a row** opens the shared player sheet (ADR-127, on the Lineup branch until it merges).
- **Desktop**: left column the title, rules line, switch, call card and both lists; right column the player sheet, opening on the best add and switching when a row or the call card is clicked, so the user can research a player before adding him.

## Why
- V1 shows every fact and reads as the same product as Home and Lineup.
- Labelled number columns can be compared down the list, and follow ADR-142.
- The player sheet on desktop gives the research a waiver decision needs (projection range, reasons, last 5 games, news) without leaving the screen, the same way Lineup's desktop works.
- The owner's call (2026-12-18).

## Trade-offs accepted
The Waivers build needs the player sheet, which is built on the Lineup branch (`p6-lineup`); Waivers is built after that sheet reaches its branch. The button opens the league in the platform's app or site; whether it can open the player's own add page depends on the platform (checked in the build).

Related: [Waivers screen spec](../Specs/Waivers-Screen.md) · [ADR-140](ADR-140-P6-Waivers-Leads-With-One-Call.md) · [ADR-141](ADR-141-P6-Waivers-Bench-Upgrades.md) · [ADR-142](ADR-142-P6-No-Middle-Dots.md) · [Decisions index](INDEX.md)
