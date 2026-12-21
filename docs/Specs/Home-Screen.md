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
- **Header**: the title "Home" only; no status line and no week switcher. Home always shows the current week ([ADR-121](../Decisions/ADR-121-P6-Home-Design.md)).
- **Three gauges** at the top, under a label naming the league ([ADR-120](../Decisions/ADR-120-P6-Home-Rings.md), [ADR-121](../Decisions/ADR-121-P6-Home-Design.md)):
  - **Lineup**: starting slots already at their best ("7/9", "2 swaps to make", amber; "9/9", "all set", green).
  - **Strength**: the roster's rest-of-season value ranked in the league ("2nd", "rest of season").
  - **Playoffs**: the record with a tick at the playoff cut ("6–3", "top 6 make it"); a percentage once the season simulation is built.
- **To-do list**, one list ranked by importance, each item shown only when it matters ([ADR-119](../Decisions/ADR-119-P6-Home-Contents.md)):
  - lineup fixes ("Allen is on bye in your FLEX: start Tre' Harris, +28.3"), with a link to Lineup;
  - injuries on starters ("Hockenson is questionable, inactives at 11:30");
  - locks soon ("Chase plays Thursday 8:15 pm: lineup locks in 3h"), when an early game affects a swap;
  - player news ("Hockenson: limited Friday · Rotowire, 2h ago"), new notes on the user's players;
  - waiver tip ("Jaydon Blue: free agent, +9.3 pts/wk, bid $26-44"), mainly Tuesday and Wednesday;
  - best trade idea ("Give Etienne, get Mayfield: +1.3 pts/wk"), only above a set gain.
- **Every league**: each league the user follows shows its items; a league with nothing to do says so in one line ("Office League: you're set").
- **Last week's recap** after a week is final: result and the best call ("Won 152-84. Best call: starting Love, 60.4").
- **How it is built** ([ADR-122](../Decisions/ADR-122-P6-Home-Build-Choices.md)): one request, `GET /api/v1/home`, gathers every league from the same services as Lineup, Waivers and Trades, so Home never disagrees with them. Strength ranks each team's best lineup by rest-of-season points per week. The waiver add and the trade idea show only when they add at least 1 point a week. Last week's best call is the close call that paid off most: a start whose best bench alternative was projected within 3 points of it, or higher, beaten by the most points (the league's own points per player); else the top scorer (ADR-122, amended in review).
- **Not on Home**: the big score card (the score strip shows the scores, U-21) and the accuracy card (the Accuracy screen).

## Design
Approved 2026-12-17 ([ADR-121](../Decisions/ADR-121-P6-Home-Design.md); mockup `mockups/p6-home-final.html`).

- **Phone, Sunday**: gauges → Before kickoff (one swap card with "Fix my lineup" inside, injuries with their deadline) → Other leagues (when one has a deadline today) → Improve your team → News on your players → Last week.
- **Phone, quiet Tuesday**: gauges → "You're set for Week 10" → Last week → Improve your team ("waivers run Wednesday") → News → Other leagues.
- **Desktop**: title across the top; left column gauges, Before kickoff, Improve your team; right column Other leagues, News, Last week; both columns start level.
- **States**: loading as grey blocks in the shape of the gauges and rows; a league needing reconnect shows "Sign in again" in its row.

![Home, phone, Sunday, light](../screenshots/p6-home-phone-sunday-light.png)
![Home, phone, quiet Tuesday, dark](../screenshots/p6-home-phone-tuesday-dark.png)
![Home, desktop, light](../screenshots/p6-home-desktop-light.png)

Other screenshots: [Sunday dark](../screenshots/p6-home-phone-sunday-dark.png), [Tuesday light](../screenshots/p6-home-phone-tuesday-light.png), [desktop dark](../screenshots/p6-home-desktop-dark.png).

## Edge cases
- No items in any league: "You're set for Week 9" and the next game time.
- A future week with no roster yet: no rings or items, the "isn't here yet" state.
- A league needing reconnect (expired ESPN cookies): its row says "Sign in again", not stale items.
- The playoff simulation needs every future week's matchups; a league whose schedule is not synced shows the record instead.
- Before week 1 and after the season: no lineup ring; the recap shows the final standing.

## Status
Shaped, decided and designed 2026-12-17 (ADR-118 to ADR-121). Built 2026-12-17 (ADR-122): `GET /api/v1/home` (`api/app/services/home.py`), the page in `web/src/app/(app)/page.tsx` with parts in `web/src/components/home.tsx` and rules in `web/src/lib/home.ts`; backend, unit and end-to-end tests pass. Reviewed and tested 2026-12-17 (/qa: 0 issues). **Shipped 2026-12-19** (PR #4 into `main`). Since then: rows read as sentences instead of dotted facts ([ADR-142](../Decisions/ADR-142-P6-No-Middle-Dots.md)), and a set league is one line ([ADR-145](../Decisions/ADR-145-P6-Polish-After-The-First-Screens.md)). Left: the playoff simulation behind the third gauge, as its own step; until then that gauge shows the team's place against the playoff cut, not a chance. Rows the test league never shows are V-71 in [Verification Gaps](../Build-Plan/Verification-Gaps.md).

Related: [UI Screens](UI-Screens.md) · [Design System](Design-System.md) · [ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
