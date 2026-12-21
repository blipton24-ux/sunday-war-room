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
- **Before any week is graded** (owner, 2026-12-21; U-02): a short message saying when the first grades appear, plus the 2022-2025 test result, average miss 5.5 points against 6.0 for a season-average guess ([ML Evaluation Report](../Build-Plan/ML-Evaluation-Report.md)), with a line saying what it covers: startable players, half PPR, no kickers or defenses, games cut short by injury left out.
- **Past weeks fill in when a league connects** (owner, 2026-12-21), so someone who joins mid-season sees a record. Today this is a script run by hand (`python -m app.scripts.look_2026 --backfill`). Training does not depend on the league, only the last step (stats to points) does, so the walk-forward models can be trained once, saved, and reused for each new league's scoring. Leagues with the same scoring already share projections.
- **Headline period** (owner, 2026-12-21): the latest week, against the usual week and the simple guess. A new week takes over from its first graded game, labelled with the games still to come ("Week 16, 15 games left") until the last one is graded. On a Friday that is one game's players, so the number can move a lot by Sunday night; the label says so. A lineup call counts once both players' games are final.
- **Under the headline and the advice record** (owner, 2026-12-21): a list of weeks and a list of positions, nothing else. The high or low lean leaves the screen (the model reports track it). No list of biggest misses.
- **Advice detail** (owner, 2026-12-21): the season total in a line or two for the league being viewed ("13 of 15 right, +120 points if you'd made them all"), with every call, right and wrong, one tap away. Saved calls also say made or skipped. A losing record is worded just as plainly.

The decisions: [ADR-155](../Decisions/ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) to [ADR-159](../Decisions/ADR-159-P6-Accuracy-For-New-Leagues.md).

### Build order
One piece of work, shipped together (owner, 2026-12-21): (1) save the advice, first because an unsaved week cannot be recovered; (2) count the same players every week; (3) fill in past weeks on connect; (4) the screen.

## Design
Agreed in the shape review, 2026-12-21; the look comes in loop step 3.

```
PHONE (390 px)                         DESKTOP (1024 px and up)
+-------------------------+            +------+----------------------+--------------+
| score strip (shell)     |            | side | score strip                         |
| Accuracy                |            | bar  +----------------------+--------------+
| Week 15, 1 game left    |            |      | Accuracy             | Lineup calls |
| Missed by 5.0 a player  |            |      | Week 15 headline     | season total |
| usual 5.2, guess 5.8    |            |      | usual, guess, range  | every call,  |
| 8 in 10 inside range    |            |      | Week by week         | open, right  |
| Lineup calls            |            |      | By position          | and wrong    |
|  total, See all calls > |            |      |                      |              |
| Week by week (rows)     |            |      |                      |              |
| By position (rows)      |            |      |                      |              |
| tabs                    |            +------+----------------------+--------------+
+-------------------------+
```

Plain rows under headings, not cards ([ADR-102](../Decisions/ADR-102-P6-Cards-Only-For-Things-You-Act-On.md)). Tap targets 44 px, contrast and keyboard use as in `DESIGN.md`. Better or worse always comes with its word, never color alone. Each week and position row reads as one sentence to a screen reader ("Week 14, backtest, missed by 5.3 points").

| Part | Loading | Empty | Error | Partial |
|---|---|---|---|---|
| Headline | Grey block in its shape | "First grades after week 10's games", then the 2022-2025 result and what it covers | What failed, Retry, last numbers kept | "Week 16, 15 games left" |
| Lineup calls | Grey lines | "No lineup calls yet this season" | Its own Retry; the headline still shows | A call waits until both games are final |
| Weeks, positions | Grey rows | Hidden until a week is graded | With the headline | Past weeks still filling in after connecting: one line saying so |

## Edge cases
- Week 1: no season average yet, so no simple guess.
- A rostered player who played but has no stats loaded (Travis Hunter, fullbacks: backlog M-44) must not be read as "did not play"; fixed with the counting.
- A traded player counts for the league he is rostered in, once.
- A call whose suggested player did not play scores 0 for him: the advice was wrong.
- A week the worker did not run has no saved advice: it falls back to a replay, labelled as one.
- A league with no graded week and no past weeks filled in yet: the empty headline.
- A losing advice record is worded as plainly as a winning one.
- Not in scope: other companies' projections, a version switch, biggest misses, grading waiver or trade advice.

## Status
Shaped (`/plan-design-review`, 13 owner decisions) and decided 2026-12-21 (ADR-155 to ADR-159), on branch `p6-accuracy`. Saving the calls (build step 1) built 2026-12-21 (`lineup_snapshots`, PR #12, merged), ahead of Design because week 16 starts 2026-12-24. **The screen in the app today is still the P1 one** ([UI Screens](UI-Screens.md)). Design (loop step 3) in progress: round 1 is `mockups/p6-accuracy.html`, three ways to open the screen (A the measure, B the season line, C the promise). The owner picked B, 2026-12-21, made playful like a year-in-review story. Round 2 is `mockups/p6-accuracy-r2.html`: B1 a tap-through reel, B2 a wall of posters, for the owner to pick. The owner chose the poster wall and asked for it simpler, the same energy, lineup calls first, no tables at all, and working every week from week 1. Round 3 is `mockups/p6-accuracy-r3.html`: four posters (lineup calls, best call, projections, positions). The owner liked it and asked for a more confident but honest voice and no week under the title: `mockups/p6-accuracy-final.html` leads with how much closer the projections are than the simple guess (10% in a full PPR league through week 15, ahead at every position), keeps the plain miss in small print, and moves the week into the posters. Waiting for approval. On approval it changes ADR-155 (trust first) and ADR-158 (weeks and positions as rows, a label on every backtest week). It uses the position colors as full panels and more motion than `DESIGN.md` allows, so the pick needs its own ADR.

Related: [UI Screens](UI-Screens.md) · [Home screen](Home-Screen.md) · [Lineup screen](Lineup-Screen.md) · [ADR-155](../Decisions/ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
