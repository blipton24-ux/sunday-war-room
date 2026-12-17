---
title: "ADR-113: NFL teams shown as color chips"
date: 2026-12-17
tags: [adr, design, p6]
status: accepted
---
# ADR-113: NFL teams shown as color chips

## Context
The owner wants team images on screen (backlog U-16). Shown on the same Lineup rows in `mockups/p6-shared-parts.html`.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| None | Shakir's row reads "BUF @ NE" in plain text | Cleanest | No team images, which the owner asked for |
| **Team color chips** | Shakir's row shows a small navy "BUF" chip, then "@ NE · Sun 1:00" | Scans fast; nothing to license | Colors are approximate brand colors, not logos |
| Chips plus fantasy team pictures | As chips, plus each fantasy team's own picture beside the scores | Real images where allowed | More to fetch and cache; user pictures vary in quality |
| Official NFL logos | Each team's logo | Most recognisable | NFL trademarks: a public app needs a license |

## Decision
NFL teams appear as **color chips**: the team's three-letter code on a small chip in its main color, white text, 4 px corners, in player rows, the player sheet and matchups. Fantasy team pictures and NFL logos are not shown.

## Why
- The owner's pick.
- No licensing needed; reads at a glance.

## Trade-offs accepted
The 32 chip colors live in one table in the web app (from `api/app/nfl_teams.py` codes) and are checked for white-text contrast (4.5:1); a team whose main color is too light uses its darker secondary. Closes U-16.

Related: [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [ADR-115](ADR-115-P6-Shared-Parts-And-States.md) · [Decisions index](INDEX.md)
