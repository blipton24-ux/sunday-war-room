---
title: "ADR-101: Theme follows the phone's setting"
date: 2026-12-17
tags: [adr, design, ui, p6]
status: accepted
---
# ADR-101: Theme follows the phone's setting

## Context
[ADR-024](ADR-024-Theme-Dark-First.md) made the app dark-first. The game-day journey includes daytime stadiums and tailgates, where dark screens are hard to read in sun, and the theme toggle left the header ([ADR-096](ADR-096-P6-Slim-Phone-Header.md)).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Follow the phone** | 1 pm outdoor game, phone on light: the app is light; at night it's dark | Matches the phone; readable in sun | Two themes must both be first-class |
| Dark-first | Always dark until changed | As today | Hard to read in sun |
| Light-first | Always light until changed | Readable outside | Glaring at night |

## Decision
The app follows the phone's light or dark setting, with an override (light, dark, match phone) in Settings. This replaces ADR-024.

## Why
- It's what phone apps normally do.
- Light or dark should come from where the app is used, and that is both.

## Trade-offs accepted
Both themes are designed together in P6 step 1b and both pass the contrast test.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-024](ADR-024-Theme-Dark-First.md) · [ADR-041](ADR-041-Accessibility-Standard.md) · [Decisions index](INDEX.md)
