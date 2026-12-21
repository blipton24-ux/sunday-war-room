---
title: "ADR-147: Rankings filters by owner: All, My team, Free agents"
date: 2026-12-20
tags: [adr, p6, ui, rankings]
status: accepted
---
# ADR-147: Rankings filters by owner: All, My team, Free agents

## Context
Every Rankings row already carries its owner ("Your team", a team name, or "Free agent"), but the only filter was by position. The two most common questions on this screen are "where do my players rank?" and "who is the best free agent?"; with about 750 players, answering either meant scrolling and reading tags.

## Options considered
**The same example** (made-up ranks): a 12-team half-PPR league, week 15; suppose your best player is 9th overall and the best free agent is 41st.

| Option | Finding the best free agent | Upside | Downside |
|---|---|---|---|
| **A. All / My team / Free agents** | Tap Free agents: he is the first row, still ranked 41 | One tap for either question | One more control on the screen |
| B. No owner filter | Scroll past 40 rostered players, reading each tag | Fewer controls | Slow for the two common questions |

## Decision
Owner, 2026-12-20: **A**. An owner filter with All, My team and Free agents, beside the position filter, both applied together. Ranks stay league-wide, so a player keeps his real rank in every view.

## Why
The owner is already on every row, so filtering by it is a small change that answers the screen's two most common questions in one tap. Keeping league-wide ranks is what makes the filtered list useful: "best free agent, 41st overall" says how good he is.

## Trade-offs accepted
Ranks in a filtered view skip numbers (9, 14, 27 for My team), which is intended. The filter runs on the screen over the list the API already sends; no API change.

Related: [Rankings screen](../Specs/Rankings-Screen.md) · [ADR-146](ADR-146-P6-Rankings-Is-A-Reference-List.md) · [ADR-148](ADR-148-P6-Rankings-Search.md) · [ADR-090](ADR-090-P4-Rankings-Screen.md) · [Decisions index](INDEX.md)
