---
title: "ADR-141: Waivers also shows bench upgrades"
date: 2026-12-18
tags: [adr, design, p6, waivers]
status: accepted
---
# ADR-141: Waivers also shows bench upgrades

## Context
Waiver value counts only what a free agent adds to the best lineup (ADR-047), so a free agent who would sit on the bench scores zero and is hidden, even when he is far better than the roster's weakest bench player. The owner wants those swaps shown too, which needs a rule for who a free agent must beat and by how much.

## Options considered
| Option | Bench rule, on the same example (a 6.8 pts/wk free-agent RB) | Upside | Downside |
|---|---|---|---|
| **A** | Beat the weakest bench player at any position: drop the backup TE at 2.1 | Finds the most dead weight | Can leave a position with no backup |
| **B** | Beat the weakest backup at the same position: drop the RB4 at 3.9 | Depth at each position stays whole | Misses cross-position swaps |
| **C** | A, but never drop the last backup at a position | A's reach with B's safety | A slightly longer rule |

Cutoff: at least 1 pt/wk better (A), 2 pts/wk (B), or any amount (C).

## Decision
Option C, narrowed by the owner: a free agent shows under "Upgrade your bench" when he beats the weakest bench player by at least 1 point a week, and the suggested drop never leaves the roster without a backup RB or WR. QB, TE, K and D/ST backups can be dropped. Players who improve the lineup stay in the lineup section and are not repeated.

## Why
- Bench spots holding dead weight are a real Tuesday decision the P2 screen could not show.
- Backups matter at RB and WR, where byes and injuries are common; one QB, TE, kicker or defense is enough for most rosters.
- The 1 pt/wk cutoff is the one Home uses for its waiver tip (ADR-122), so both screens agree.
- The owner's call (2026-12-18).

## Trade-offs accepted
Bench value is a player-against-player comparison of points per week, not a measured gain to the team; how much a backup is worth as injury cover is not modelled.

## Amended in review (2026-12-19)
A free agent is compared only with a bench player of a comparable position: RB, WR and TE with each other (they share flex slots), a QB with a QB, a kicker with a kicker, a defense with a defense. Without this, a free-agent QB scoring 18 a week "upgraded" a bench kicker scoring 7, and a bench upgrade list could tell the owner to add a second QB and drop the kicker (found by /code-review). The owner's rule is otherwise unchanged; this narrows "any position" to positions whose points can be compared.

## Amended in design (2026-12-18)
"Improve your lineup" shows a free agent only when he adds at least 0.5 points a week to the best lineup (it showed any gain above zero before). The owner's call: a smaller bar than the bench's 1 point, since a lineup gain is measured on the whole team.

Related: [Waivers screen spec](../Specs/Waivers-Screen.md) · [ADR-047](ADR-047-Waivers-Value-Added.md) · [ADR-122](ADR-122-P6-Home-Build-Choices.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Decisions index](INDEX.md)
