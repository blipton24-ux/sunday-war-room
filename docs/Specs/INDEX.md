---
title: "Specs index"
date: 2026-11-08
tags: [index, spec]
---
# Specs

What No Huddle is and how it's put together. Read these before building.

## The product
- [Product Vision](Product-Vision.md): the one-line pitch, users, principles
- [Features by Phase](Features-by-Phase.md): what ships in P1-P8, and what is done
- [Non-Goals](Non-Goals.md): what No Huddle deliberately won't do
- [Open Questions](Open-Questions.md): undecided items and when they're needed

## How it is built
- [Architecture](Architecture.md): services, responsibilities, code layout, scheduled jobs, cross-cutting rules
- [Data Model](Data-Model.md): every table, including the NFL data the model trains on
- [API](API.md): the `/api/v1` endpoints and conventions
- [Projection Model](Projection-Model.md): the live model (2.1.0), the 1.0.0 fallback, rest of season, integrity rules, evaluation

## How it looks
- [UI Screens](UI-Screens.md): the map of every screen, which ones P6 has redone and which still look old
- [Design System](Design-System.md): brand, tokens, layout and shared parts

## One spec per screen (P6)
- [Home](Home-Screen.md): an attention list with gauges, across every league
- [Lineup](Lineup-Screen.md): the call first, then the roster; open the platform and check back
- [Matchup](Matchup-Screen.md): the strip grows into the scoreboard, mirrored head-to-head rows, Around the league
- [Waivers](Waivers-Screen.md): one call first, then lineup adds and bench upgrades
- [Rankings](Rankings-Screen.md): a reference list of every player with owner filter and search
- [Player sheet](Player-Sheet.md): opened by tapping any player: projection, reasons, season grid, usage
- [Accuracy](Accuracy-Screen.md): the lineup-call record, then how close the projections were, as four posters (merged 2026-12-22)
- [Settings](Settings-Screen.md): leagues first, one row each with a panel, then connections, appearance and account (merged 2026-12-24)

## One spec per feature (P5)
- [Playoff Odds](Playoff-Odds.md): the season simulation behind playoff and title odds, and how its accuracy is proved

Up: [Home](../README.md)
