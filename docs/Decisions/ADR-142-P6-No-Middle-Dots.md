---
title: "ADR-142: No middle dots between words"
date: 2026-12-18
tags: [adr, design, p6]
status: accepted
---
# ADR-142: No middle dots between words

## Context
The first Waivers mockups joined facts with middle dots ("RB · DAL · 14.1 pts/wk") and put plain numbers in outlined pill tags. The owner said both make the screens look machine-made and asked for a rule. The P2 to P6 code uses the dot in at least 14 files (Home, Matchup, Waivers, Trades, Rankings, Accuracy, Settings, onboarding, the player row).

## Options considered
| Option | A waiver row, on the same example | Upside | Downside |
|---|---|---|---|
| **A** | "Jalen McMillan WR" then "Drop Kendrick Bourne, bid $8–14", with Scores 11.2 and Adds +3.4 in labelled columns | Reads like a person wrote it; numbers line up down the list | Column headers to build |
| **B** | Keep the dots | No work | The look the owner rejected |

## Decision
Option A, as a DESIGN.md rule: no middle dots or bullets between words in the app's text. Write a short sentence, use a comma, or give each fact its own labelled column. Plain numbers go in columns, not pill tags; tags stay for status words (START, Q, LIVE).

## Why
- The owner's call (2026-12-18): dot-joined facts and pill tags read as machine-made.
- Labelled columns let numbers be compared down a list, which a dotted line can't do.

## Trade-offs accepted
Existing screens still use the dot; each screen drops it in its own P6 loop (backlog U-28).

Related: `DESIGN.md` (repo root, Do's and Don'ts) · [Waivers screen spec](../Specs/Waivers-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
