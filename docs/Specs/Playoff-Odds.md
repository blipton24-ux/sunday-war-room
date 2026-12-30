---
title: "Playoff Odds"
date: 2026-12-28
tags: [spec]
---
# Playoff Odds

## Purpose
Answer "what are my chances?": the rest of the season is played out thousands of times, giving each team's odds to make the playoffs and to win the title. The Strategy screen, trades and waivers are to be judged by these odds ([ADR-171](../Decisions/ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md)), so they come first and have to be right.

## Users
A manager during the week, seeing where the team stands and what this week's game is worth.

## Behaviour
- Home's third gauge, today the record against the playoff cut, is to show playoff odds all regular season and title odds once the playoffs start, with no percentage switch ([ADR-178](../Decisions/ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md), [ADR-120](../Decisions/ADR-120-P6-Home-Rings.md)).
- Whole percentages, with "over 99%" and "under 1%" ([ADR-177](../Decisions/ADR-177-P5-How-The-Season-Simulation-Works.md)).
- Moves (trades, waivers, move builder) are to use title odds once the team is fairly safe (about 75%) and playoff odds before that; the "once fairly safe" part is a reading of the owner's words, and the exact line is open ([ADR-171](../Decisions/ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md), [ADR-178](../Decisions/ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md)).
- The same runs give bye odds, expected wins, the spread of seeds, and the odds if you win or lose each remaining game (shown by the Strategy screen, part 2).
- A league with rules not yet supported shows its record as today, and says why.
- Odds are worked out after each league sync and saved, so Home only reads them.
- The schedule is saved in its own step after the sync, so it can't make a sync fail.
- No odds outside the NFL regular season: Home keeps a settled "Champion" or "Out", otherwise it shows the record.
- "Out" and "Champion" come from real results, even when the bracket doesn't fit.
- Odds older than the last finished sync show "not ready yet".
- Missing playoff scores mean no odds.

### Inputs
Rosters, each player's weekly points and range, the lineup slots, the whole schedule, records, the league's rules, injury rates by position and a random seed.

### One simulated season, for every team
1. **Who is available:** known injuries and byes as today, plus random future injuries at the position's average rate and length ([ADR-174](../Decisions/ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md)). A player already hurt gets no second injury for the same weeks.
2. **Lineup:** each week the team starts its best available players, so a backup steps in when a starter is out.
3. **Score:** each starter gets a random score from his projected range.
4. **Standings:** wins are added to the real record, ties are broken by the league's rule, and the top teams go in.
5. **Bracket:** the playoffs are played out to a champion.

This is done 10,000 times. A team in the playoffs in 7,200 of them shows 72% (made-up numbers).

### How it is built
- Written new, using ideas from the earlier project and none of its code ([ADR-176](../Decisions/ADR-176-P5-The-Season-Simulation-Is-Written-New.md)). The simulator is `api/app/model/season_sim.py`, with no database access.
- The same seed gives the same answer, so odds don't flicker and a trade can be compared before and after.
- It refuses to run if the schedule and teams don't match.
- Speed: a whole season at 10,000 runs took 3.4, 2.0 and 1.7 seconds for the three saved leagues (goal: under 5).

### Data to store
| Table | One row per | Holds |
|---|---|---|
| `league_schedule` (built) | league, week and home team | Home and away team (away empty for no opponent); kept apart from `matchups` so live scores and recaps are untouched |
| `season_odds` (built) | team per week | The saved odds, with `result` (champion, knocked or missed), kept as history so part 2 can show how they moved |

Also built: `teams.points_for` (fantasy points scored in the standings games, default 0) and `teams.division` (empty without divisions). The league's saved rules gain the tiebreaker, divisions, reseeding, the extra weekly game against the league median, and the name of any rule the simulation can't follow. See [Data Model](Data-Model.md).

### Accuracy gate
**Nothing goes on screen until this passes. It passed on 2026-12-28** (results below).
- **Saved leagues:** weeks 1 to 14 of each, replayed with only what was known then. A small sample that catches big mistakes.
- **Practice leagues:** made-up leagues filled with real players from past seasons and scored with what really happened, building on `api/app/scripts/evaluate_ros.py`. Hundreds of them, so "said 70%" can be checked against "happened about 70% of the time".
- Early seasons are used to tune, the latest two only to check. If the odds are too sure, uncertainty about how good each team is gets added.
- **It must beat both simple guesses:** the current standings, and a coin flip for every game.
- Compared with the earlier project's simulator, injuries off, to catch mistakes.
- Reported with and without future injuries, and whether 75% is the right line.
- Hand-worked cases: a clinched team is 100% and an eliminated one 0%, playoff odds add up to the number of spots, title odds to 100%, ties go to the right team, a bye week, a two-week round, a hurt starter replaced by his backup.

### Replay results
Full report: [Playoff Odds Replay](../Build-Plan/Playoff-Odds-Report.md). Held-out seasons 2024 and 2025, 200 practice leagues with no roster moves; the score is the Brier score (lower is better).

| Playoff odds | Brier |
|---|---|
| These odds | 0.1453 |
| Coin flip for every game | 0.1539 |
| Current standings | 0.1581 |

- **A modest edge:** about 6% lower error than coin flips and 8% lower than the standings. Teams given 70-80% made the playoffs 78% of the time.
- **Early in a season the odds know little:** in week 1 they score 0.237 against a coin flip's 0.245.
- **Future injuries made no measurable difference** to accuracy (0.1453 with and without).
- Title odds also beat both guesses, by less (0.0763 against 0.0776 and 0.0789).
- **Limits:** practice leagues use the script's own draft and moves, and two held-out NFL seasons are little evidence.

### Platform fields checked
The builder's check against real replies, read-only, on 2026-12-28:

| Platform | Confirmed | Not confirmed (V-88 to V-91) |
|---|---|---|
| ESPN | Divisions, the playoff reseed flag, the seeding rule, playoff team count, regular-season period count, home-team bonus, each team's division, final seed, points for, and the full schedule in one request | A median-game field (none seen) |
| Sleeper | Playoff seed type, the median-game flag, points for, matchup pairings | The division fields; what the seed-type values mean (1 is treated as reseed); whether pairings come back for future regular-season weeks |

## Design
The third of Home's dials shows the odds where the record was, with the record in small text beneath. The label is "Playoff odds", changing to "Title odds" with a small trophy in the playoffs ([ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md), chosen by the owner over a separate odds row and a card on top). Mockup, with made-up data: `mockups/p5-home-odds.html`.

| State | In the dial |
|---|---|
| Before the season | A percentage on a dashed arc, "0-0, too early" |
| Regular season | The percentage, the record beneath |
| Nearly safe or nearly out | "over 99%" or "under 1%" |
| In the playoffs | Title odds, with the trophy |
| Won the title | "Champion", with the trophy, instead of "over 99%" (owner, 2026-12-29) |
| Knocked out, or missed | "Out"; swaps and waivers stay on Home |
| Unsupported league | The record, labelled "Playoffs", and a line saying why |
| Not calculated yet | A dash, "not ready yet" |

## Edge cases
- **In the playoffs (step 6):** the real bracket is read, so teams that are out show no odds and title odds start from who is left. Consolation games are ignored.
- **A beaten team put through by hand:** the league shows no percentages, and no false "Out" (but see backlog M-57).
- **Unsupported league rules:** a home-team bonus, an unknown playoff tiebreaker or unknown seeding: the record, and why (backlog P-43).
- **Two-week regular-season matchups:** unsupported; the record is shown.
- **Tiebreakers and divisions** differ by league, so odds near the cut depend on reading them right.
- **Projections far ahead** are less certain; the practice leagues show whether the odds admit that.
- **The current week:** scores already in are ignored (backlog M-47).
- **An empty kicker or defense slot** scores 0 (backlog M-48).
- **A commissioner editing future pairings** is only noticed if the current week's pairings changed too (backlog P-42).
- **Fill-in players:** projections don't lower a backup when the starter returns ([backlog M-45](../Build-Plan/Improvement-Backlog.md)). Measured in the replay: no effect on accuracy worth a change.

## Status
2026-12-29: **built, tested and reviewed; approved to ship.** Built on branch `p5-playoff-odds`. Steps 1 to 4 (2026-12-28) passed the accuracy gate; steps 5 to 7 followed, and four reviews ended with "ship". The two "Out" cases (backlog M-52, M-53) and a failed end-of-season read (one ESPN follower's refused login meant no champion was saved) are fixed. API 1007 passed on the final code; web 320 and the browser tests were run before those three fixes. Home's design: [ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md). Platform fields: see below. The saved leagues are already in their playoffs, so proof comes from replays; a real regular season is V-87 in [Verification Gaps](../Build-Plan/Verification-Gaps.md). Decisions: ADR-171, ADR-174, ADR-176, [ADR-177](../Decisions/ADR-177-P5-How-The-Season-Simulation-Works.md), [ADR-178](../Decisions/ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md).

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [Home screen](Home-Screen.md) · [Projection Model](Projection-Model.md) · [Specs index](INDEX.md)
