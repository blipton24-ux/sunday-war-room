---
title: "Home screen"
date: 2026-12-17
tags: [spec, p6, home]
---
# Home screen

## Purpose
Home answers one question: "do I need to do anything?" across every league the user follows ([ADR-118](../Decisions/ADR-118-P6-Home-Is-An-Attention-List.md)).

## Users
A manager opening the app: Sunday morning before kickoff (fix the lineup), a weekday (waivers, news, trades), Monday or Tuesday (how last week went).

## Behaviour
- **Two kinds of league on one page**: the league picked in the switcher fills the page; every other league is one line under Other leagues, and tapping it switches to it ([ADR-119](../Decisions/ADR-119-P6-Home-Contents.md)).
- **Header**: the title "Home" only. No week switcher: Home always shows the current week ([ADR-121](../Decisions/ADR-121-P6-Home-Design.md)).
- **Three gauges** under the league's name ([ADR-120](../Decisions/ADR-120-P6-Home-Rings.md)):
  - **Lineup**: starting slots already at their best. "7/9, 2 swaps to make" in amber, or "9/9, all set" in green.
  - **Strength**: how his best lineup ranks in the league for the rest of the season. "2nd, rest of season".
  - **Playoffs**: his record, filled to his place in the standings, with a tick at the cut. "6–3, top 6 make it". Before playoff odds it was a standing, not a chance. Built 2026-12-29: this dial now shows the playoff odds, then title odds in the playoffs, with the record beneath ([ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md), [Playoff Odds](Playoff-Odds.md)).
- **Before kickoff**, shown only when something needs doing:
  - **Swaps**: one card with the number of swaps and their total gain, a line for each ("▲ Harris for ~~Allen~~, Allen is on bye, +28.3") with a "locks 1:00 pm" tag when one of the two plays later today, and the **Fix my lineup** button to Lineup.
  - **Questionable starters**: "Hockenson is questionable", what to do about it, and when his status is due.
  - Nothing to do: "You're set for Week 10. Your lineup is the best it can be."
- **Improve your team**: at most one waiver add ("Jaydon Blue is a free agent. Adds 9.3 a week to your lineup. Drop Gay, bid $26–44.") and one trade idea ("Give Etienne, get Mayfield. With Riverside, adds 1.3 a week for you."). Each shows only when it adds at least 1 point a week.
- **News on your players**: the three newest notes this week, with who reported it and when.
- **Last week**: WON, LOST or TIED, the score, his record and the best call ("Best call: starting Flowers over Vaki (+9.2)"). The best call is a start whose best bench alternative was projected within 3 points of him, or higher, and that beat it by the most; with no such call, the top scorer.
- **Other leagues**: one line each with a colored dot and the most urgent thing: "2 swaps to make", "Hockenson is questionable, 11:30 am", "1 thing to look at", "reconnect ESPN", or "you're set".
- **One request**: `GET /api/v1/home` gathers every league from the same services as Lineup, Waivers and Trades, so Home never disagrees with them ([ADR-122](../Decisions/ADR-122-P6-Home-Build-Choices.md)).
- **Not on Home**: a big score card (the score strip has the scores) and accuracy (its own screen).

## Design
Approved 2026-12-17 ([ADR-121](../Decisions/ADR-121-P6-Home-Design.md); mockup `mockups/p6-home-final.html`).

- **Phone, Wednesday to Sunday**: gauges → Before kickoff → Improve your team → News → Last week → Other leagues.
- **Phone, Monday and Tuesday** (Eastern): Last week comes right after Before kickoff, then Improve your team and News.
- **Any day**, when another league has a swap or a questionable starter due later today, Other leagues moves up to right after Before kickoff.
- **Desktop**: title across the top; left column gauges, Before kickoff, Improve your team; right column Other leagues, News, Last week; both columns start level.
- **States**: loading as grey blocks in the shape of the gauges and rows; a league needing reconnect says "reconnect ESPN" in its row, and shows the shared Reconnect state when it is the one picked.

![Home, phone, Sunday, light](../screenshots/p6-home-phone-sunday-light.png)
![Home, phone, quiet Tuesday, dark](../screenshots/p6-home-phone-tuesday-dark.png)
![Home, desktop, light](../screenshots/p6-home-desktop-light.png)

Other screenshots: [Sunday dark](../screenshots/p6-home-phone-sunday-dark.png), [Tuesday light](../screenshots/p6-home-phone-tuesday-light.png), [desktop dark](../screenshots/p6-home-desktop-dark.png).

## Edge cases
- Nothing to do: "You're set for Week 9". The next game time planned beside it is not built (backlog U-36).
- A league needing reconnect (expired ESPN cookies): its row says "reconnect ESPN", not stale items.
- No lineup for the week (before week 1): the Lineup gauge shows a dash and "no lineup yet".
- A roster not projected yet: the Strength gauge shows a dash and "not projected yet".
- A league that has not said how many teams make the playoffs: the third gauge shows the place ("3rd of 12") with no tick.
- An empty starting spot: the swap line reads "Harris for an empty FLEX, fills an empty spot".

## Status
Shaped, decided and designed 2026-12-17 (ADR-118 to ADR-121). Built 2026-12-17 (ADR-122): `GET /api/v1/home` (`api/app/services/home.py`), the page in `web/src/app/(app)/page.tsx` with parts in `web/src/components/home.tsx` and rules in `web/src/lib/home.ts`; backend, unit and end-to-end tests pass. Reviewed and tested 2026-12-17 (/qa: 0 issues). **Shipped 2026-12-19** (PR #4 into `main`). Since then: rows read as sentences instead of dotted facts ([ADR-142](../Decisions/ADR-142-P6-No-Middle-Dots.md)). Left: the playoff simulation behind the third gauge, now P5 part 1 ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)); until then that gauge shows the team's place against the playoff cut, not a chance. Rows the test league never shows are V-71 in [Verification Gaps](../Build-Plan/Verification-Gaps.md).

Related: [UI Screens](UI-Screens.md) · [Design System](Design-System.md) · [ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
