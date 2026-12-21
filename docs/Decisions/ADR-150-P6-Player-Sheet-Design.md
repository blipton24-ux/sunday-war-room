---
title: "ADR-150: Player sheet design: team-color card, season grid, matchup tiles"
date: 2026-12-20
tags: [adr, p6, ui, design, player-sheet]
status: accepted
---
# ADR-150: Player sheet design: team-color card, season grid, matchup tiles

> Amended 2026-12-20 by [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md) (one 18-week grid; Coming up folded in) and [ADR-154](ADR-154-P6-Empty-Spots-And-Live-Season-Square.md) (no ring on his best week).

## Context
The player sheet built with Lineup ([ADR-127](ADR-127-P6-Player-Sheet-Built-With-Lineup.md)) read as plain and wordy: a grey Rank/Value box on top, long reason lines, grey last-5 bars. The owner asked for a more playful, better-looking sheet with more useful facts, before Rankings starts opening it.

## Options considered
**The same example** (made-up numbers): Jahmyr Gibbs, week 15, projected 19.4 against Chicago.

| Option | What the sheet shows | Upside | Downside |
|---|---|---|---|
| **V1 Trading card** | A Detroit-blue card with "RB2" large behind his name; big 19.4; reasons with points | Playful, his identity first | Uses team color beyond the small chip |
| V2 Box score with tabs | Plain header; This week, Season, News tabs; six-number box | Least text | Facts hidden behind tabs |
| V3 The story | "Expect about 19. Could hit 30." first | Plain for casual players | The big sentence repeats the numbers |

Round 2 finished V1 three ways (bars and tiles, line and list, week grid and strip).

## Decision
Owner, 2026-12-20: V1's card on top, with:
- the projection with fewer words beside it (the game and "▲ 1.6 over his usual");
- **This season** as the week grid (one square a week, darker for a bigger game, best week ringed), then season totals;
- **Coming up** as four colored tiles (this week and three more): green Easy for a defense in the easiest third against his position, amber Fair for the middle third, red Tough for the toughest third, the word always in the tile and no key;
- **How much he plays** as four tiles (snaps, carries, targets, red zone touches over the last 3 games with the change from his season);
- no keys under the grid or the tiles. Last 5 games is replaced by the season grid.

Replaced in part 2026-12-20 by [ADR-152](ADR-152-P6-Season-Grid-And-Value-Tiers.md): the season grid and Coming up are one 18-week grid, and Why keeps only the left arrow.

## Why
The owner wanted it playful and pleasing to look at, with less text. The team-color card makes the sheet feel like the player's own; the grid shows a whole season at a glance; the tile colors make a tough week stand out, and each carries its word, so color is never the only signal (DESIGN.md).

## Trade-offs accepted
- The mockup showed points beside each reason ("+1.9"); the model gives each reason a direction and strength, not points ([ADR-084](ADR-084-P4-Explanations-As-Directions-With-Facts.md)), so the built sheet shows the reason's fact with its arrows (↑↑) instead.
- Team color now fills the card at the top of the sheet, not only the small chip; DESIGN.md is updated to allow it there only.
- The season grid, Coming up and How much he plays need an API addition; the data is stored already.
- The Easy/Fair/Tough thirds use points allowed to his position this season; a defense's early weeks count as much as recent ones (a later refinement could weight recent weeks).

Related: [Player sheet](../Specs/Player-Sheet.md) · [ADR-098](ADR-098-P6-Player-Sheet.md) · [ADR-127](ADR-127-P6-Player-Sheet-Built-With-Lineup.md) · [ADR-113](ADR-113-P6-Team-Color-Chips.md) · [Decisions index](INDEX.md)
