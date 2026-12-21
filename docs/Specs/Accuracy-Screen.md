---
title: "Accuracy screen"
date: 2026-12-21
tags: [spec, p6, accuracy]
---
# Accuracy screen

## Purpose
Accuracy answers "can I trust these numbers?" first, and "did the app's lineup advice help me?" second (owner, 2026-12-21).

## Users
A manager after a week is final, checking how close the projections were before relying on them for the next week.

## Behaviour
- **Trust first**: one plain verdict on the projections at the top of the screen (owner, 2026-12-21).
- **Advice below it**: how the app's lineup calls did, on the same screen without a tap (owner, 2026-12-21). Shown as a season record: a team gets about one call a week, too few to judge a single week.
- **What the advice record counts** (owner, 2026-12-21): past weeks are a **replay**, the best lineup from the pre-game projections against the lineup the manager started, so it only holds swaps not made. From when it ships, the app **saves its last suggestion before each kickoff** and grades every one, split into calls made and calls skipped. The two are labelled apart. Advice is only saved while the worker runs.
- **Who counts** (owner, 2026-12-21): every player rostered in the league who played that week, in live and backtest weeks alike. Players who were out are left out, so injuries no longer make the miss look smaller (week 15 of 2026, full PPR league: 4.95 on 233 players, not 4.23 on 284). A player expected to play and scratched late counts as neither right nor wrong.
- **What the miss is compared with** (owner, 2026-12-21): the app's own usual week, and a simple guess, each player's season average so far. In a full PPR league over 2026 weeks 2-14 ours was 5.2 against 5.8, and better in every week 2-15. Other companies' projections stay out of the app ([ADR-066](../Decisions/ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md)). Week 1 has no season average, so it shows only the app's own number.
- **Weeks the app was not running** keep a label on every row, as today (owner, 2026-12-21; [ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)): from the 2027 season every week should be live, so the labels go away by themselves.
- **Current model only, no version switch** (owner, 2026-12-21; closes U-17): each new version gets its past weeks filled in at release, and until then the screen falls back to the previous version's record. The Ship Reports compare versions.

### Still to decide
- The state before any week is graded (U-02).

## Design
To come in loop step 3.

## Edge cases
To come with the decisions above.

## Status
Being shaped (loop step 1), 2026-12-21, on branch `p6-accuracy`. Nothing built.

Related: [UI Screens](UI-Screens.md) · [Home screen](Home-Screen.md) · [Lineup screen](Lineup-Screen.md) · [ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
