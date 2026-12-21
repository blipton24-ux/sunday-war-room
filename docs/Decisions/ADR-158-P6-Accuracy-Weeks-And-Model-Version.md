---
title: "ADR-158: Accuracy weeks: labels stay, a new week shows from its first game, current model only"
date: 2026-12-21
tags: [adr, p6, ui, accuracy]
status: amended
---
# ADR-158: Accuracy weeks: labels stay, a new week shows from its first game, current model only

## Context
Three rules decide what the weeks on the screen mean: how backtest weeks are marked ([ADR-087](ADR-087-P4-Ship-By-Backtest.md)), when an unfinished week becomes the headline, and whether older model versions can be shown (backlog U-17).

## Options considered
**The same example:** the Friday of 2026 week 16, one of 16 games graded, model 2.1.0 live since week 15.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Wait for all games | The headline stays on week 15 until the last game is graded | The number never changes | Out of date all weekend and on Monday |
| Wait until only Monday is left | Week 15 stays until Sunday night | Rests on most of the week | A rule to explain |
| **From the first game, labelled** | "Week 16, 15 games left" | Always current | About one game of players: it can move a lot by Sunday |

## Decision
Owner, 2026-12-21:
1. **A new week is the headline from its first graded game**, labelled with the games still to come.
2. **Backtest weeks keep a label on every row**, not one dividing line. From 2027 every week should be live, so the labels go away.
3. **The current model only, no version switch** (closes U-17). A new version gets its past weeks filled in at release; until then the screen falls back to the previous version's record, as today.

## Why
The label keeps an unfinished week honest. Next week's numbers come from the current model, so its record is the one that matters; the Ship Reports compare versions.

## Trade-offs accepted
Early in a week the headline is a small sample. Every release must fill in past weeks.

## Amended
2026-12-21: the week rows (no tables; one line names the weeks worked out afterwards) changed by [ADR-160](ADR-160-P6-Accuracy-Poster-Wall.md) after the design rounds.

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-155](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-087](ADR-087-P4-Ship-By-Backtest.md) · [Decisions index](INDEX.md)
