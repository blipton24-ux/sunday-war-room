---
title: "ADR-123: Lineup leads with the call"
date: 2026-12-17
tags: [adr, design, p6, lineup]
status: accepted
---
# ADR-123: Lineup leads with the call

## Context
Shape step of the Lineup loop (P6 step 3). The page still had the P1 layout: a score card, a "lineup check" card with a win ring, a Top performers poster shelf, then Starters and Bench, five things competing for the first look. Since step 1 the score strip shows the score on every screen (ADR-112), and Home now shows a swap card with "Fix my lineup" that leads here (ADR-121).

## Options considered
| Choice | Options, on the same example (Sunday 11:30, two swaps worth +28.3 and +4.1) | Picked |
|---|---|---|
| What leads | A the Volt call card listing every swap, advice under it, then Starters and Bench; B roster first with SIT / START tags in the rows; C today's order restyled | A |
| Score card | A drop it (the score strip shows it, the call card shows the win chance change); B a one-line "Projected 118.2 vs 104.5" | A |
| Top performers posters | A drop them; B a plain "Best so far" line once games start; C keep them restyled | A |
| No swap worth making | A a plain "You're set" row with a green check, no Volt; B the Volt card saying "no changes"; C nothing | A |
| Several swaps and advice | A one display-type line per swap on the Volt card, advice as plain rows under it with a CLOSE tag; B photo boxes inside the card | A |
| A finished week | A one plain result line ("Final: you scored 152.4 (projected 141.0) · Won 152–84"); B the same plus a hindsight best lineup; C rows only | A |
| Rules we can't score (U-03) | A one muted line under Bench, tap for the list; B under the call card; C only in the player sheet | A |
| Screen readers | A each swap read as "Start Tre' Harris, sit Josh Allen, gains 28.3 points", live points not announced on every change; B leave to Build | A |

## Decision
Lineup shows, in order: the title with the week switcher, the call (the Volt call card with one line per swap, "Start **Harris**, sit ~~Allen~~ **+28.3**", the win chance change and the Open button of ADR-124) or the "You're set" row ("You're set: your best lineup is in. Projected 118.2 · win chance 61%"), the Questionable advice and slot moves as plain rows with a CLOSE tag, Starters, Bench, and the "Not counted: N of your league's scoring rules" line. No score card and no Top performers shelf. A finished week replaces the call with the plain result line. Each swap has a spoken label that says start, sit and the gain in words.

## Why
- DESIGN.md: "the call reads first", and the user arrives from Home wanting the full list of changes.
- Volt marks the one action; with nothing to do, the page stays quiet.
- The score and the "big day" players are already on the score strip and (in step 4) Matchup; each section keeps one job.
- Boxes inside a card and decorative card rows are against ADR-102.
- Strikethrough is invisible to screen readers (ADR-105).

## Trade-offs accepted
No hindsight "best possible" score for a finished week (it needs a new calculation; not in the backlog unless the owner asks). Who is having a big day is left to Matchup (step 4).

## Result
Designed 2026-12-17 ([ADR-128](ADR-128-P6-Lineup-Design.md)): the owner added a slot tag to every line of the call and moved slot moves inside the call card, under the swap they belong to; Questionable advice stays under the card.

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [ADR-124](ADR-124-P6-Lineup-Open-The-Platform-And-Check-Back.md) · [ADR-102](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-121](ADR-121-P6-Home-Design.md) · [Decisions index](INDEX.md)
