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
**Changed by the design ([ADR-160](../Decisions/ADR-160-P6-Accuracy-Poster-Wall.md)):** the lineup calls now lead, and there are no week or position lists; the rest of this section still holds.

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
Owner-approved 2026-12-21 after three rounds: `mockups/p6-accuracy-final.html` ([ADR-160](../Decisions/ADR-160-P6-Accuracy-Poster-Wall.md)). A wall of four posters in the position colors, ink text in both themes:

1. **Our lineup calls** (green): the record huge, a stamp per call (check or cross), what making every call was worth, the latest week's calls in a dark strip (or "no calls, your lineup was already our best one", or calls still to play), and "See all N calls", the only list on the screen.
2. **Best call so far** (blue, from two calls): the two players' points in tiles, and the worst miss ("One we'd like back"). After the season: "Call of the year".
3. **Our projections beat the simple guess** (Volt): weeks won against each player's average, "% closer this season", and the plain miss in small print. Week 1: "Players who landed in the range we gave", as "3 in 4".
4. **Closer at every position** (purple): to-scale bars for the positions we beat the guess at; the others named in words.

Before week 1: the calls poster at 0–0 and "We went 4 for 4 on past seasons" (2022 to 2025). After the season the title is "Your season in review". Desktop: three columns, calls on the left over two rows, positions across two columns; full width, no right column. Entrance motion on this screen only, off under reduced motion. One small line under the posters names the weeks worked out afterwards; another says when past weeks are still filling in.

Screens checked 2026-12-21 in the browser at 320, 390, 1360 and 1680 px, light and dark, for every state (before week 1, week 1, mid-season, losing, season over, no team picked): nothing overflows.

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
Shaped and decided 2026-12-21 (ADR-155 to ADR-159), designed (ADR-160) and built on branch `p6-accuracy` the same day: the screen, the reshaped `GET /api/v1/leagues/{id}/accuracy`, the counting rules, and past weeks filled in after a league connects. Saving the calls shipped first (PR #12). Merged into `main` 2026-12-22 (PR #15, `c0fcd90`).

Related: [ADR-160](../Decisions/ADR-160-P6-Accuracy-Poster-Wall.md) · [UI Screens](UI-Screens.md) · [Home screen](Home-Screen.md) · [Lineup screen](Lineup-Screen.md) · [ADR-155](../Decisions/ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
