---
title: "ADR-170: Ask is a button on every screen, not a tab"
date: 2026-12-28
tags: [adr, design, navigation, ai, p5]
status: accepted
---
# ADR-170: Ask is a button on every screen, not a tab

> Amended 2026-12-28 by [ADR-172](ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md): on the phone, Ask is a round glass button to the right of the bar.

## Context
[ADR-097](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md) kept a fourth bar slot for Chat in P5. Strategy now takes a place on the bar ([ADR-169](ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md)), so the assistant needed another way in.

## Options considered
| Option | Asking "should I trade my WR for two RBs?" from the Matchup screen | Upside | Downside |
|---|---|---|---|
| **A. Strategy tab and an Ask button** | Tap Ask where you are | One tap from anywhere; five bar buttons | A floating button takes space on every screen |
| B. Strategy and Chat tabs | Tap Chat on the bar | A familiar tab | Six buttons on the bar |
| C. Chat tab, Strategy under More | Tap Chat on the bar | Five buttons | Strategy is two taps away |

## Decision
Option A, chosen by the owner on 2026-12-28: **Ask** (the AI chat) is a button on every screen, not a tab. Its look and position are not designed. It is P5's last part, and not built.

## Why
- A question usually comes from whatever screen is open.
- The bar keeps room for Strategy.

## Trade-offs accepted
The button must not cover numbers or the bar; checked when it is designed.

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [ADR-018](ADR-018-AI-Agent-With-RAG.md) · [ADR-097](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md) · [Decisions index](INDEX.md)
