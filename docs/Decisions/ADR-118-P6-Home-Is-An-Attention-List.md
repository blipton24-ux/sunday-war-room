---
title: "ADR-118: Home answers "do I need to do anything?""
date: 2026-12-17
tags: [adr, design, p6, home]
status: accepted
---
# ADR-118: Home answers "do I need to do anything?"

## Context
In the step 1 build, about half of Home repeated other screens: the big score card repeats the score strip shown on every screen, plus Matchup and Lineup (backlog U-21), and the accuracy card repeats the Accuracy screen. Only the status line and the Heads up list were Home's own. The owner asked whether Home is needed at all.

## Options considered
| Option | What happens, on the same example (Sunday 11 am, Week 9, Allen on bye in the FLEX) | Upside | Downside |
|---|---|---|---|
| **A** | Home is a ranked to-do list: "2 things before kickoff: start Tre' Harris for Allen (+28); Hockenson questionable". The score card and accuracy card come off. A quiet week says "You're set" | Each screen answers one question; room for news, waivers and alerts | Home looks empty on quiet days unless designed well |
| **B** | No Home; the app opens on Lineup with the alerts on top | One screen fewer | Waiver and news alerts have nowhere to go; Lineup gets crowded |
| **C** | Home as it is, minus the score card | Least work | Still a page to scroll past |

## Decision
Option A. Home's one job is "do I need to do anything?" The big score card and the accuracy card leave Home. The status line stays.

## Why
- Each tab answers one question: Home "anything to do?", Lineup "who starts?", Matchup "am I winning?"
- It gives later features (news, push alerts in P8, Chat in P5) a natural place.
- The owner's call (2026-12-17).

## Trade-offs accepted
A quiet week shows little on Home; the design has to make "you're set" feel finished, not empty.

Related: [Home screen spec](../Specs/Home-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
