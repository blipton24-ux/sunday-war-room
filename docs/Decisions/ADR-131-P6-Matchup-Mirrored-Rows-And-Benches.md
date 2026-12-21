---
title: "ADR-131: Matchup rows: mirrored plain rows, folded benches, every player opens the sheet"
date: 2026-12-17
tags: [adr, matchup, p6]
status: accepted
---
# ADR-131: Matchup rows: mirrored plain rows, folded benches, every player opens the sheet

> Amended 2026-12-20 by [ADR-149](ADR-149-P6-Matchup-All-Numbers-Bold.md): every number is bold; no "leader bold, other muted". The mirrored rows and folded benches stand.

## Context
Matchup's head to head was 18 small rounded boxes (9 slots × 2 sides), against DESIGN.md's "lists are plain rows, cards only for things you act on" (ADR-102); on a 390 px phone the avatars were already hidden and names cut. The leading number was bronze, a color DESIGN.md no longer has. Benches were not shown, and only the user's players could be tapped.

## Options considered
| Question | Options, on the same example (WR2: your Ja'Marr Chase 31.4 Final vs their Garrett Wilson 8.2, 3rd 4:12) | Chosen |
|---|---|---|
| Row shape | **A** mirrored plain rows ("J. Chase 31.4 · WR · 8.2 G. Wilson"), 9 rows; **B** stacked pairs with the full player row, 18 rows; **C** keep the boxes | A |
| Leader | **A** bold `text` against `text-muted`; **B** green (reads as good for you even when their player leads); **C** a Volt mark (outside Volt's places) | A |
| Benches | **A** starters only, as before; **B** a folded "Benches · You 22.0 · Them 14.5" section, closed by default | B |
| Tapping | **A** every player opens the player sheet; **B** only the user's | A |

## Decision
- **Rows**: one mirrored plain row per starting slot with a 1 px `line` under it, no boxes: the user's player and number on the left, the slot tag (DESIGN.md tag size) in the centre, the opponent's number and player on the right. Small avatars from about 420 px wide; on a phone, initial and last name with the team code. Live: points so far and the clock ("8.2 · 3rd 4:12"); Final: "31.4 Final"; upcoming: projection and kickoff; bye: BYE.
- **Leader**: the higher number in each row in bold `text`, the lower in `text-muted`; no color. *Replaced 2026-12-20 by [ADR-149](ADR-149-P6-Matchup-All-Numbers-Bold.md): every number bold.*
- **Benches**: a folded section under the starters, closed by default, with each side's bench total (points so far, or projected before kickoff); opened, both benches as mirrored rows paired by position order. Bench points never count toward the score or the win chance; IR and taxi players are left out. The matchup response gains both benches.
- **Tapping**: every player on Matchup, the user's, the opponent's and those in other matchups (ADR-132), opens the shared player sheet (ADR-098). Each half of a row is its own tap target of at least 44 px.
- **Screen readers**: each row reads as one sentence ("WR: Ja'Marr Chase 31.4, final, against Garrett Wilson 8.2, 3rd quarter 4:12"); live points are not announced on every change (as on Lineup).

## Why
- The owner's calls (2026-12-17). Matchup compares slot against slot, and reading across does that in one glance, as Sleeper and ESPN lay it out.
- No new colors: color stays for meaning (START, SIT, LIVE).
- Benches complete the picture without changing anything until opened (the owner chose this over the recommended starters only).

## Trade-offs accepted
Names are shortened on a phone (the sheet has the full name). Benches need an API change (`TeamSide` gains a bench list) and an OpenAPI export and client regeneration.

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md) · [ADR-098](ADR-098-P6-Player-Sheet.md) · [ADR-125](ADR-125-P6-Lineup-Rows-Live-Points-And-Tags.md) · [ADR-127](ADR-127-P6-Player-Sheet-Built-With-Lineup.md) · [Decisions index](INDEX.md)
