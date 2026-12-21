---
title: "ADR-128: Lineup design: call lines with slot tags, moves inside the call"
date: 2026-12-17
tags: [adr, design, p6, lineup]
status: accepted
---
# ADR-128: Lineup design: call lines with slot tags, moves inside the call

> Amended 2026-12-20: the last-5-games chart on the player sheet was replaced by the season grid ([ADR-150](ADR-150-P6-Player-Sheet-Design.md), [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md)). The call lines stand.

## Context
Step 3 (Design) of the Lineup loop. The owner compared three looks for the Volt call card on the same Sunday page (`mockups/p6-lineup.html`), chose V1 (one display-type line per swap), and asked for the slot on every line, because a start/sit often means moving players between slots, as when a running back can only come in at FLEX. The final page is `mockups/p6-lineup-final.html`.

## Options considered
| Choice | Options shown, on the same example (Sunday 11:30, McConkey out, Vaki and Irving on the bench) | Picked |
|---|---|---|
| Call card look | V1 one line per swap with the reason under it; V2 the same lines with both players' faces; V3 a Slot / Start / Sit / Gain grid like a play-call wristband | V1 |
| Slots and moves | A no slot shown, moves as advice rows under the card (ADR-123); B a slot tag on every line and each move the swap needs under it, inside the card | B (owner, 2026-12-17) |

## Decision
- **Call lines**: an outlined slot tag ("FLEX", "RB") in `on-brand`, then "Start **Vaki**, sit ~~McConkey~~", the gain on the right and the reason under it ("McConkey is out").
- **Moves inside the call**: a slot change the lineup needs sits under the swap it belongs to, "↳ Move **Harris** from FLEX to WR", on a faint ink tint inside the Volt card (`LineupOut.moves`, matched to the swap whose slot it fills; a move with no swap, such as the flex placement of ADR-082, gets its own line with its reason). This replaces "slot moves as plain rows" in ADR-123; Questionable advice stays under the card.
- **Rows**: the moved starter's row has a muted outlined "TO WR" tag beside the START / SIT / CLOSE tags of ADR-125; an Out starter shows "Out" in red and "–" instead of a projection.
- **Last 5 games in the player sheet** (owner, 2026-12-17): after "Why", five bars of his fantasy points in his last five games played, scored with the league's rules, oldest first, each with its points on top and week and opponent under it; a dashed line at this week's projection; "avg 7.9" and any bye or missed week named in the heading line ("week 10 was a bye"). Bars in `text-muted` at 80% (4.0:1 light, 4.6:1 dark), no Volt; one spoken label lists all five. `recent_games` in `GET /players/{id}/projection` goes from 4 to 5 games.
- **Screen reader**: "FLEX: start Sione Vaki, sit Ladd McConkey, gains 13.3 points. Then move Tre' Harris from FLEX to WR."
- **Everything else** as decided in ADR-123 to ADR-127, checked with `apple-design` (contrast and tap sizes in the [Lineup screen spec](../Specs/Lineup-Screen.md)).

## Why
- The owner's call: what the user does in Sleeper is a slot change, so the call says which slot.
- One card holds every change to make; the move under its swap shows why it is needed.
- V1 keeps the reason line, which makes a swap trustworthy, and matches DESIGN.md's call card.

## Trade-offs accepted
A long name ("McConkey") wraps the line to two rows on a 390 px phone; accepted rather than shrinking the call. Matching a move to its swap needs a small rule in the API or web code, written in Build.

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [ADR-123](ADR-123-P6-Lineup-Leads-With-The-Call.md) · [ADR-125](ADR-125-P6-Lineup-Rows-Live-Points-And-Tags.md) · [ADR-082](ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [Decisions index](INDEX.md)
