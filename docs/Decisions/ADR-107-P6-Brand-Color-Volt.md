---
title: "ADR-107: The brand color is Volt"
date: 2026-12-17
tags: [adr, design, brand, p6]
status: accepted
---
# ADR-107: The brand color is Volt

## Context
P6 starts the brand fresh. The owner wanted one appealing color that separates No Huddle from other fantasy apps, used sparingly. Research on 2026-12-17 found the category is dark navy or black with one bright accent: Sleeper cyan, FantasyPros purple and yellow, ESPN red, Underdog yellow and sky blue, theScore and FanDuel blue. Candidates were shown on the same Week 15 lineup screen (`mockups/p6-brand-colors.html`), then the final two on five screens in both themes (`mockups/p6-volt-vs-orange.html`, screenshots `p6-brand-*.png`).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **Volt** `#C8F031` | The Week 15 call card "Start Shakir, sit Coker" is electric yellow-green with dark text; the leader's points on Matchup read as ahead | Most distinctive; feels like football gear; no clash with START green, SIT red or CLOSE amber | Bright; needs a darker olive for text on light grounds |
| Blitz orange `#FF5A1F` | The same card in pylon orange | Warm game-day energy | CLOSE had to turn purple; orange numbers sit near SIT red |
| Ultramarine `#2A36E0` | A calm blue call card | Calm, readable | Blends with the many blue sports apps |
| Copper, Lime, Jersey teal, Punt pink, today's bronze | Same screen in each | Each had a look | Copper and Lime stand out less; teal sits near Sleeper; pink judged a poor fit for the audience; bronze is the old look |

## Decision
Volt `#C8F031` is the brand color, with dark text `#12140F` on it. It appears only on the logo mark, the call card, primary buttons, the LIVE tag, the win bar, the range band and the active-tab indicator. On light grounds, Volt-colored text and thin lines use `brand-ink` `#4F6A00`.

## Why
- The owner picked it after comparing five screens in Volt and Blitz orange, in light and dark.
- No fantasy app owns it, and it keeps green, red and amber free for start, sit and close.

## Trade-offs accepted
Volt itself is 2.6:1 on the light ground, so text and the tab line use the olive `brand-ink` (5.4:1). Contrast is checked in both themes by the axe test.

Related: `DESIGN.md` (repo root) · [Design System](../Specs/Design-System.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [ADR-032](ADR-032-Visual-Sunday-War-Room-Style.md) · [ADR-106](ADR-106-P6-Name-No-Huddle.md) · [Decisions index](INDEX.md)
