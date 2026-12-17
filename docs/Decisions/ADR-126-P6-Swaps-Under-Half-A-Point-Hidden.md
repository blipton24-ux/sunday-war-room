---
title: "ADR-126: Swaps under half a point are not shown"
date: 2026-12-17
tags: [adr, lineup, p6]
status: accepted
---
# ADR-126: Swaps under half a point are not shown

## Context
Backlog U-18: the lineup advice suggested Shakir in for Coker for +0.05 points (the owner's roster, week 13), against player ranges of about ±8 points. Home's trade and waiver tips already use a cutoff of 1 point per week (ADR-122, Home build).

## Options considered
| Option | What happens, on the same example (Shakir for Coker, +0.05; a +0.7 swap) | Upside | Downside |
|---|---|---|---|
| **A 0.5 points** | Shakir/Coker hidden; the +0.7 swap shown | Drops the noise, keeps small real gains | A second number beside Home's 1-point tips |
| **B 1 point plus a "Coin flip" line** | Both moved to a muted "Coin flip, your choice: Shakir or Coker (+0.4)" line | One number across the app | Another line on the page |
| **C No cutoff** | Both shown, as before | Complete | Noise |

## Decision
A swap that gains less than 0.5 points is not shown, on Lineup and in Home's Lineup gauge and swap card, so the two screens agree. If only such swaps remain, the lineup counts as set. The cutoff lives in one place (the API or one shared helper).

## Why
- The owner's call (2026-12-17): small real gains such as +0.7 are still worth seeing; +0.05 is not.

## Trade-offs accepted
Home's tips (1 point per week) and the swap cutoff (0.5 points) differ; they measure different things (a season-long move against one week's slot). Home's gauge and swap card are updated in the Home or Lineup build.

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [Home screen](../Specs/Home-Screen.md) · [ADR-082](ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
