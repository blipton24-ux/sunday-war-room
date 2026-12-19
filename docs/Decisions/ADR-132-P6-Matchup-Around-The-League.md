---
title: "ADR-132: Around the league: the week's other matchups on Matchup"
date: 2026-12-17
tags: [adr, matchup, p6]
status: accepted
---
# ADR-132: Around the league: the week's other matchups on Matchup

## Context
Backlog U-08: Matchup showed only the user's own game; the old mockup had "1 / 5" arrows to page through the league. Every matchup of the week is already stored (`matchups` table, written by the sync), but the matchup view is built around the user's team (`views.matchup_view`).

## Options considered
| Option | What happens, on the same example (a 10-team league, Week 14, 2:40 pm, 4 other games) | Upside | Downside |
|---|---|---|---|
| **A A list at the bottom** | "Office Guy 102.3 – 98.1 Pat's Team · LIVE · 58%", one row each; tap opens that matchup | Every score in one scan | 4-5 more rows |
| **B Arrows** | "‹ 1 / 5 ›" by the title pages through games | No room taken | One game at a time; a second pair of arrows beside the week arrows |
| **C Later** | U-08 stays in the backlog | Nothing to build | A common Sunday question unanswered |

Desktop right column: **A** Around the league, with the player sheet opening there when a player is clicked; **B** the player sheet, as on Lineup.

## Decision
**A**, and on desktop **A**.
- Under the user's rows, an "Around the league" list: one plain row per other matchup of the week with both teams, both scores, LIVE or FINAL, and the win chance of the team listed first.
- Tapping a row opens that matchup in the same layout: the strip grows to that pair's scoreboard, their starters head to head, with "Back to my matchup". Changing the week returns to the user's own matchup.
- With no game for the user this week (a playoff bye, knocked out, preseason): one plain line, "No game for you this week: first-round bye", and Around the league leads the page.
- Desktop: the right column (ADR-104) shows Around the league, always in view; clicking a player opens his sheet there, and Close brings the list back.
- The API gains a list of the week's matchups and the matchup view for any pair in the user's league.

## Why
- The owner's calls (2026-12-17): "how's the rest of the league doing?" in one glance, reusing the screen already built; on desktop there is room to watch the whole league.

## Trade-offs accepted
Two API changes (a list endpoint; the matchup view for any pair), with tests that a user only sees matchups of leagues they belong to. Other teams' win chances need their projections, which the hourly compute already makes for every rostered player.

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-104](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md) · [ADR-129](ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
