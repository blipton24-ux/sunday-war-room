---
title: "ADR-130: Tapping the score strip opens Matchup"
date: 2026-12-17
tags: [adr, matchup, shell, p6]
status: accepted
---
# ADR-130: Tapping the score strip opens Matchup

## Context
The score strip is on top of every screen (ADR-112), but tapping it did nothing; only the logo was a link (to Home). A score is the thing people tap to see the game behind it, and with ADR-129 the strip is Matchup's scoreboard.

## Options considered
| Option | What happens, on the same example (on Lineup at 2:40 pm, the strip reads 84.2 – 71.0) | Upside | Downside |
|---|---|---|---|
| **A Tap opens Matchup** | Matchup opens and the strip grows into the scoreboard | The obvious target does the obvious thing | The strip becomes a button on every screen |
| **B As before** | Nothing happens; Matchup is one tab away | No shell change | A tap on the score that does nothing feels broken |

## Decision
**A.** Tapping the scores in the strip opens Matchup from any screen. On Matchup, tapping the slim strip scrolls to the top and grows it again. The logo still goes Home. The strip is announced as one button: "Matchup: you 84.2, Riverside 71.0, 61% to win".

## Why
- The owner's call (2026-12-17); clickable things should act clickable, and the strip and Matchup's scoreboard are now the same part.

## Trade-offs accepted
A shell change on every screen, with its own end-to-end test; the tap area is the strip's full height (at least 44 px).

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-129](ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-105](ADR-105-P6-Accessibility-Basics.md) · [Decisions index](INDEX.md)
