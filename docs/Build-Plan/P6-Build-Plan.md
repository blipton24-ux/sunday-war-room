---
title: "P6 Build Plan"
date: 2026-12-17
tags: [build-plan, ui, design]
---
# P6 Build Plan: UI/UX overhaul

## Goal
Rework the theme, the layout and every screen of No Huddle, phone-first, so the app looks like one designed product and a store app later needs no redesign ([ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md)). The shared design system and layout come first. Each screen then gets its own run of [the loop](../Process.md) (Shape, Decide, Design, Build, Review, Test, Ship), with its own spec.

## Status
**Closed 2026-12-28** ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)): everything built here is merged. What was left moved to P5 or P8. Where each step ended:

| Step | Screen | State |
|---|---|---|
| 1 | Brand, theme and layout | Merged 2026-12-19 (PR #4) |
| 2 | Home | Merged 2026-12-19 (PR #4); the playoff simulation moved to P5 part 1 |
| 3 | Lineup | Merged 2026-12-19 (PR #5, then #4) |
| 4 | Matchup | Merged 2026-12-19 (PR #6) |
| 5 | Waivers | Merged 2026-12-19 (PR #8, polish PR #9) |
| 6 | Trades | Moved to P5 part 3 |
| 7 | Rankings | Merged 2026-12-21 (PR #11) |
| 8 | Accuracy | Merged 2026-12-22 (PR #15) |
| 9 | Player sheet | Merged 2026-12-21 (PR #11) |
| 10 | Settings | Merged 2026-12-24 (PR #16), main's CI green |
| 11 | Sign in and Onboarding | Moved to P8, not started |
| 12 | Chat ready | Moved to P5 part 7, not started |

Built but not yet seen on a real phone or a live Sunday: V-50 to V-71 in [Verification Gaps](Verification-Gaps.md).

## Steps
Each step is one loop run. A screen's step includes every button, its phone and desktop layouts ([ADR-104](../Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)), the shared states ([ADR-099](../Decisions/ADR-099-P6-Shared-Screen-States.md)) and the backlog items listed with it.

- [x] 1. **Brand, theme and layout**: a fresh start, not a cleanup of the current look (owner, 2026-12-17). Spec: [Design System](../Specs/Design-System.md). In this order:
  - [x] 1a. **Name**: **No Huddle**, replacing Sunday War Room ([ADR-106](../Decisions/ADR-106-P6-Name-No-Huddle.md))
  - [x] 1b. **Colors and type**: Volt brand color, laminate and graphite, Schibsted Grotesk and Source Sans 3 (`DESIGN.md` (repo root), [ADR-107](../Decisions/ADR-107-P6-Brand-Color-Volt.md) to [ADR-110](../Decisions/ADR-110-P6-Shapes-Spacing-And-Motion.md)), replacing [ADR-032](../Decisions/ADR-032-Visual-Sunday-War-Room-Style.md)
  - [x] 1c. **Logo**: leaning arrowheads on a Volt tile ([ADR-111](../Decisions/ADR-111-P6-Logo-Leaning-Arrowheads.md), SVG masters in `design/logo/`); with 1d, the app's text switches to No Huddle: wordmark (`web/src/components/shell/logo.tsx`), manifest (`web/src/app/manifest.ts`, `manifest.test.ts`), the `layout.tsx` title, sign-in and onboarding copy, email sender (`web/src/lib/server/email.ts`), `web/public/offline.html`, the install card
  - [x] 1d. **Layout and shared parts** (designed: [ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md) to [ADR-115](../Decisions/ADR-115-P6-Shared-Parts-And-States.md); built with the rest of step 1): header, bottom tabs and More, page frame, buttons, inputs, cards, player avatar, and the shared loading, empty and error patterns. Backlog: U-14, U-09, P-22, U-15, U-16, U-05, U-03, U-11
- [x] 2. **Home**: shaped and decided 2026-12-17 ([Home screen spec](../Specs/Home-Screen.md), ADR-118 to ADR-120): an attention list across every league, three rings (Lineup, Strength, Playoffs; the playoff simulation is its own build step), last week's recap. Designed 2026-12-17 (ADR-121: gauges, ordered list, no week switcher). Built 2026-12-17 (ADR-122: one `/home` endpoint). Reviewed (/code-review, /simplify; best call made close calls only) and tested (/qa: 0 issues, phone and desktop, both themes) 2026-12-17. Shipped 2026-12-19 in PR #4 (`95c68f6`). The playoff simulation stays open as its own step. Backlog: U-04, U-07, U-21, U-23
- [x] 3. **Lineup**: shaped 2026-12-17 ([Lineup screen spec](../Specs/Lineup-Screen.md), 15 owner decisions): the call first with Open Sleeper and an automatic check back, no score card or posters, live points in rows, swaps under 0.5 points hidden, the player sheet built here (moved from step 9). Decided (ADR-123 to ADR-127). Designed 2026-12-17 (ADR-128: V1 lines with a slot tag on each, moves inside the call; `mockups/p6-lineup-final.html`). Built 2026-12-17 on branch `p6-lineup`, tests first (`e16c6ae` API: 0.5-point cutoff and last 5 games; `eb2e2b9` web: the call, rows, player sheet); 766 API, 183 web unit and 114 E2E tests pass. Reviewed (/code-review, /simplify) and tested 2026-12-18 (/qa on the real leagues, phone and desktop, both themes: six issues found and fixed, each with a regression test; backlog P-33, U-33). Shipped 2026-12-19: PR #5 into `p6-ui`, then #4 into `main` (`95c68f6`), CI green; 188 web unit and 116 E2E tests. Backlog: U-18, U-04, U-03, U-05, U-21
- [x] 4. **Matchup**: shaped 2026-12-17 ([Matchup screen spec](../Specs/Matchup-Screen.md), 15 owner decisions in the design review): the strip grows into the scoreboard and shrinks on scroll, mirrored head-to-head rows, folded benches, Around the league, a "needs 7.7 to win" line, tapping the strip opens Matchup. Decided 2026-12-17 (ADR-129 to ADR-133). Designed 2026-12-18 (ADR-134: V2 box score, rows right under it, `mockups/p6-matchup-final.html`). Built 2026-12-19 (M1 to M7; M8 waits for a live Sunday), reviewed and QA'd, shipped 2026-12-19 as PR #6 (merged to `main`). 2026-12-20: every number bold (ADR-149), a desktop frame (ADR-153), empty spots (ADR-154), in PR #11. Open: V-58, V-59, V-63, V-64, U-29, U-30. Backlog: U-08, U-07, U-21, U-03
- [x] 5. **Waivers**: shaped and decided 2026-12-18 ([Waivers screen spec](../Specs/Waivers-Screen.md), ADR-140, ADR-141): one call first, Rest of season / This week kept, bench upgrades at 1+ pt/wk keeping a backup RB and WR, lineup adds at 0.5+ pt/wk. Designed 2026-12-18 (ADR-142 no middle dots, ADR-143: Volt call card, number columns, player sheet on desktop). Built 2026-12-18 (ADR-144): endpoint, call card, lists, button, Home lines as sentences; the player sheet followed once `p6-lineup` was merged (3043495). Reviewed 2026-12-19 (/code-review: a Home test left on the old wording, bench compared across positions, Home doing bench work it did not need; all fixed, ADR-141 amended; /simplify: reuse of `kickoffLabel`, `plural`, `signed`) and tested (browser check at 390, 360 and 1280 px, light and dark: 0 console errors, 0 failed requests, no sideways scroll, no tap target under 44 px on the screen). Player sheet built 2026-12-19 (a tap on the call card or a row opens it on a phone; the desktop right column starts on the best add and follows the selected row). Reviewed and tested (/code-review: nits only, fixed). Shipped 2026-12-19 as PR #8 (CI green, merged to `main`).
  - **Polish after the first screens** (ADR-145, 2026-12-19, branch `p6-polish`): rank and value in the player sheet and on waiver rows, the chart's dashed line at his average, missed past weeks filled in on sync, a padded Matchup tap box, finished scores in Volt, Waivers opening on This Week with 3 rows per list and an Add button on every row, no league name under page titles, no middle dots anywhere (U-31), a one-line "You're set". Shipped 2026-12-19 as PR #9 (CI green, merged to `main`). Open: V-65, V-66
- [ ] 6. **Trades** (ideas and the analyzer): deferred by the owner on 2026-12-20; moved to [P5](P5-Build-Plan.md) part 3 on 2026-12-28 ([Open Questions](../Specs/Open-Questions.md) #14)
- [x] 7. **Rankings**: shaped and decided 2026-12-20 on branch `p6-rankings` ([Rankings screen spec](../Specs/Rankings-Screen.md), ADR-146 to ADR-148): a reference list with no call card, opening on rest of season; owner filter (All, My team, Free agents); name search; rows open the player sheet. Designed (ADR-151, `mockups/p6-rankings-final.html`), built, reviewed and tested 2026-12-20 (137 E2E, 243 web unit). Tiers became 10-point value bands (ADR-152). Shipped 2026-12-21 as PR #11 (merged to `main`)
- [x] 8. **Accuracy**: shaped and decided 2026-12-21 on branch `p6-accuracy` ([Accuracy screen spec](../Specs/Accuracy-Screen.md), ADR-155 to ADR-159), designed as a wall of posters with the lineup calls first (ADR-160) and built the same day: the screen, the counting rules, past weeks filled in after a league connects, and the stats fix for fullbacks and two-way players (M-44). Saving the lineup calls shipped first (PR #12, merged). Merged 2026-12-22 (PR #15). Backlog: U-02 and U-17 closed.
- [x] 9. **Player sheet** (new): one sheet opened by tapping any player, over the current screen; built in step 3 with Lineup (ADR-127), added to the other screens here. Redesigned 2026-12-20, taken before Rankings (owner): [Player sheet spec](../Specs/Player-Sheet.md), ADR-150 (team-color card, season grid, Easy/Fair/Tough tiles, how much he plays; `mockups/p6-player-sheet-final.html`). Built 2026-12-20 (API `season` on the player endpoint; sheet redrawn; 805 API, 237 web unit, 131 E2E tests). Reviewed 2026-12-20 (his games found by id; unloaded weeks left out). Then one 18-week Season grid (ADR-152) and a live square (ADR-154). Shipped 2026-12-21 as PR #11 (merged to `main`). Open: V-67, V-68. Backlog: U-20
- [x] 10. **Settings** and the league menu: shaped and decided 2026-12-24 ([Settings screen spec](../Specs/Settings-Screen.md), ADR-161 to ADR-164); designed the same day (ADR-165, amended by ADR-167; the phone's More sheet, ADR-166); built, reviewed and tested 2026-12-24 on branch `p6-settings` (870 API, 295 web unit and 158 browser tests passed, 1 skipped); merged 2026-12-24 (PR #16). Backlog: U-12 (the install card only; the prompt itself waits for push alerts in P8)
- [ ] 11. **Sign in and Onboarding** (Sleeper, ESPN, the private-league cookie steps, the Reconnect ESPN state), and reaching Sign out and Delete account with no followed leagues (U-37): **moved to P8** on 2026-12-28, to be done before anyone other than the owner uses the app
- [ ] 12. **Chat ready for P5**: **folded into P5** part 7 on 2026-12-28; the chat opens from a button, not a tab ([ADR-170](../Decisions/ADR-170-P5-Ask-Button-On-Every-Screen.md))

The owner sets the order as each step ends; so far: 1 to 5, then the player sheet (9), Rankings (7), Accuracy (8).

### Backlog UI items and where they go
Where each item was sent when P6 was planned. What happened to each is in the [Improvement Backlog](Improvement-Backlog.md).

| ID | Item | Step | Note |
|---|---|---|---|
| U-14 | Typed text too dark in inputs | 1 | Fix in the shared input style, plus a typed-value contrast test |
| U-09 | Phone-size check of every screen | 1, then every step | Step 1 sets the 390 px and 360 px check; each screen passes it |
| P-22 | Login-needed badge on the league switcher | 1 | Part of the header |
| U-15 | Some player photos missing | 1 | Cause found on a real league, fixed in the shared avatar |
| U-16 | Team images (NFL logos, fantasy team avatars) | 1 | Needs a decision (sources, licensing, fallback) |
| U-05 | One plain explanation of projection numbers | 1 | A shared "what this number means" sheet, used by every screen |
| U-03 | Show scoring rules we can't score | 1 | A shared note style, placed per screen |
| U-11 | Last-known data when offline | 1 | Kept on screen while the app is open ([ADR-100](../Decisions/ADR-100-P6-Offline-Keeps-Data-While-Open.md)); saving on the phone stays open for P8 |
| U-04 | Games in progress labelled | 2, 3 | |
| U-07 | "Projected final" below the live score | 2, 4 | Check what the live work already fixed first |
| U-18 | Hide swaps that gain almost nothing | 3 | Threshold decided with the Lineup screen |
| U-08 | Browse the league's other matchups | 4 | Needs an endpoint for all matchups of a week |
| U-02 | Accuracy empty state | 8 | Built (ADR-160) |
| U-17 | Accuracy version picker | 8 | Closed (ADR-158) |
| U-20 | Points over the last starter on a Player screen | 9 | In the player sheet |
| U-12 | Prompt people to install | 10 | Card only in P6; the prompt waits for P8 |

Not in P6: U-19 (needs push alerts, P8) and U-06 (ESPN image terms, a legal check before public launch, P8).

## Verification
- Every screen passes the axe contrast test in both themes and the phone-size tests at 390 px and 360 px.
- Every screen is seen working in a browser on a phone-sized window, with screenshots in `docs/screenshots/`.
- `/design-review` on each running screen, and `/web-agent-testers:test-site` once the main tabs are done.
- One look on a real phone (V-01) before P6 is merged.
- Anything not yet seen working goes in [Verification Gaps](Verification-Gaps.md).

Related: [Features by Phase](../Specs/Features-by-Phase.md) · [UI Screens](../Specs/UI-Screens.md) · [Design System](../Specs/Design-System.md) · [ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md) · [ADR-094](../Decisions/ADR-094-One-Loop-Process-And-Note-Templates.md) · [ADR-032](../Decisions/ADR-032-Visual-Sunday-War-Room-Style.md) · [Improvement Backlog](Improvement-Backlog.md) · [Build Plan index](INDEX.md)

## Design Review Completion Summary
Review of step 1 (brand, theme and layout) with `/plan-design-review`, 2026-12-17. Screens get their own review in their own loop.

```
+====================================================================+
|         DESIGN PLAN REVIEW — COMPLETION SUMMARY                    |
+====================================================================+
| System Audit         | no DESIGN.md yet (1b creates it); UI scope  |
| Step 0               | 2/10; focus: step 1 only, no mockups yet    |
| Pass 1  (Info Arch)  | 4/10 → 8/10 after fixes                    |
| Pass 2  (States)     | 3/10 → 8/10 after fixes                    |
| Pass 3  (Journey)    | 6/10 → 7/10 (storyboard recorded)          |
| Pass 4  (AI Slop)    | 5/10 → 7/10 after fixes                    |
| Pass 5  (Design Sys) | 2/10 → 6/10 (values wait for 1b)           |
| Pass 6  (Responsive) | 6/10 → 9/10 after fixes                    |
| Pass 7  (Decisions)  | 10 resolved, 5 deferred to steps 1a-1d     |
+--------------------------------------------------------------------+
| NOT in scope         | written (4 items)                           |
| What already exists  | written                                     |
| TODOS.md updates     | 0 (the Improvement Backlog is used)         |
| Approved Mockups     | 0 generated (owner chose: after 1b)         |
| Decisions made       | 10 added to plan (ADR-096 to ADR-105)       |
| Decisions deferred   | 5 (listed below)                            |
| Overall design score | 2/10 → 6/10                                 |
+====================================================================+
```

**Journey (Pass 3):** Sunday 11 am, check the week, "I know where I stand" (Home) → 11:30, fix the lineup before kickoff, confident (Lineup, player sheet) → 1-7 pm at a bar or stadium, glance at live scores, excited not confused (Matchup, offline) → Tuesday, waivers and trades, ahead of the league (Waivers, Trades).

**NOT in scope:** each screen's own layout (its own loop and review); saving data on the phone for offline (U-11 option B, P8); push and install prompts (U-19, U-12, P8); ESPN image terms (U-06, before public launch).

**What already exists:** semantic Tailwind tokens (`surface`, `ink`, `accent`...), the axe contrast test (ADR-041), phone-size tests at 390 and 360 px (`web/e2e/mobile.spec.ts`), Menu, Toast and Ring components (`web/src/components/ui/`), the headshot cache with initials fallback (ADR-037), safe-area padding in the header.

### Implementation Tasks
- [x] **T1 (P1, human: ~1d / CC: ~1h)**: shell: slim phone header, four-tab bar ready for Chat, pull-to-refresh, theme setting in Settings. Surfaced by Pass 1 (ADR-096, ADR-097). Files: `web/src/components/shell/`. Verify: header and nav tests at 390 and 360 px. Built: score strip (ADR-112), four tabs + More with the league switcher, pull-to-refresh (`pull-to-refresh.tsx`), theme choice in Settings; E2E at 390 and 360 px.
- [x] **T2 (P1, human: ~1d / CC: ~1h)**: five shared state components and the offline "as of" behavior. Pass 2 (ADR-099, ADR-100). Verify: unit tests per state; E2E with the API stopped. Built: offline banner, "Couldn't update" banner that keeps the data (`StaleBanner` in `Gate`); E2E offline test. The failed-refresh banner is not yet seen (Verification Gaps).
- [x] **T3 (P1, human: ~4h / CC: ~20min)**: theme follows the phone, override in Settings. Pass 4 (ADR-101). Verify: E2E in both color schemes, axe in both. Built: "Match my phone" first in Settings; E2E and axe in both schemes.
- [x] **T4 (P1, human: ~1d / CC: ~1h)**: desktop shell: sidebar, two-column frame, right-hand panel slot. Pass 6 (ADR-104). Verify: desktop E2E at 1280 px. Built: sidebar from 1024 px with the score strip over the page; the right-hand panel slot waits for the screen loops.
- [x] **T5 (P2, human: ~1d / CC: ~1h)**: accessibility basics in shared parts, with tests. Pass 6 (ADR-105). Verify: focus-ring, reduce-motion and 200% zoom tests. Built: focus ring, reduced motion, 320 px reflow tests.
- [x] **T6 (P2, human: ~2h / CC: ~10min)**: `DESIGN.md` and a test that web tokens match it. Pass 5 (ADR-103). Built: `web/src/lib/design-tokens.test.ts` (12 colors, both themes).

### Unresolved Decisions
None: every step 1 design decision is made (ADR-106 to ADR-115).

## Design Review: Lineup (step 3)
Shape review of the Lineup screen with `/plan-design-review`, 2026-12-17; the result is the [Lineup screen spec](../Specs/Lineup-Screen.md).

```
+====================================================================+
|         DESIGN PLAN REVIEW — COMPLETION SUMMARY (LINEUP)           |
+====================================================================+
| System Audit         | DESIGN.md present; page still in P1 style   |
| Step 0               | 2/10; all seven passes                      |
| Pass 1  (Info Arch)  | 2/10 → 8/10 (call first; no score card,     |
|                      | no posters)                                 |
| Pass 2  (States)     | 3/10 → 8/10 (You're set, live rows, final)  |
| Pass 3  (Journey)    | 6/10 → 8/10 (Open Sleeper, check back)      |
| Pass 4  (AI Slop)    | 6/10 → 8/10 (lines, not boxes)              |
| Pass 5  (Design Sys) | 5/10 → 8/10 (player sheet now, row tags,    |
|                      | unscored line)                              |
| Pass 6  (Responsive) | 5/10 → 8/10 (desktop sheet, screen reader)  |
| Pass 7  (Decisions)  | 1 resolved (0.5-point cutoff), 0 deferred   |
+--------------------------------------------------------------------+
| NOT in scope         | written (3 items)                           |
| What already exists  | written                                     |
| TODOS.md updates     | 0 (the Improvement Backlog is used)         |
| Approved Mockups     | 0 (loop step 3, Design)                     |
| Decisions made       | 15                                          |
| Decisions deferred   | 0                                           |
| Overall design score | 2/10 → 8/10                                 |
+====================================================================+
```

**Journey:** Home "Fix my lineup" (anxious) → the call (two changes, clear) → Open Sleeper (one tap) → back: "Checking Sleeper…" → "You're set" (relief) → 2 pm, live points in the rows (excited).

**NOT in scope:** hindsight "best possible" for a finished week (needs a new calculation; owner chose the plain result line); live "big day" players (Matchup, step 4); visual mockups (loop step 3).

**What already exists:** the shared player row, avatar, team chips and verdict tags (step 1); `Gate` states and banners; pull-to-refresh and `POST /leagues/{id}/refresh`; `LineupOut` with swaps, moves, Questionable plans and win chances; `PlayerLine` with `game_status`, live points and the game clock; locked players already kept out of swaps (`app/model/lineup.py`).

### Implementation Tasks (Lineup)
All shipped 2026-12-19. L6's last-5-games chart was later replaced by the season grid (ADR-150, ADR-152).

- [x] **L1 (P1)**: page order: drop `ScoreHero` and `TopPerformers` from Lineup; title, call, advice, Starters, Bench, unscored line. Files: `web/src/app/(app)/lineup/page.tsx`, `web/src/components/lineup.tsx`.
- [x] **L2 (P1)**: Volt call card with one display-type line per swap, a slot tag on each and the slot moves it needs under it (ADR-128), win chance change, Open Sleeper / Open ESPN link; "You're set" row; finished-week result line.
- [x] **L3 (P1)**: hide swaps under 0.5 points (API or one shared helper, so Home's gauge and swap card use the same cutoff).
- [x] **L4 (P1)**: refresh on return after Open Sleeper, "Checking Sleeper…" state, failure keeps the call with the shared banner.
- [x] **L5 (P1)**: row states: live points with clock and lock, Final, verdict tags only on rows that change.
- [x] **L6 (P1)**: the player sheet and number sheet (ADR-098, ADR-114), with the last 5 games chart (ADR-128; `recent_games` limit 4 → 5, then export OpenAPI and regenerate the client), on desktop in the right column opening on the top swap's player.
- [x] **L7 (P2)**: unscored-rules line with its list; screen-reader labels for swaps; no live announcements.
- Verify: unit tests per state, E2E at 390/360/320 px and 1280 px, axe in both themes.

### Unresolved Decisions
None: every Lineup shape decision is made; they are recorded as ADRs in step 2.

## Design Review: Matchup (step 4)
Shape review of the Matchup screen with `/plan-design-review`, 2026-12-17; the result is the [Matchup screen spec](../Specs/Matchup-Screen.md).

```
+====================================================================+
|         DESIGN PLAN REVIEW — COMPLETION SUMMARY (MATCHUP)          |
+====================================================================+
| System Audit         | DESIGN.md present; page still in P1 style   |
| Step 0               | 3/10; all seven passes                      |
| Pass 1  (Info Arch)  | 3/10 → 8/10 (strip grows into the           |
|                      | scoreboard; Around the league)              |
| Pass 2  (States)     | 3/10 → 8/10 (no opponent, final, clocks)    |
| Pass 3  (Journey)    | 5/10 → 8/10 ("needs 7.7 to win", strip tap) |
| Pass 4  (AI Slop)    | 5/10 → 8/10 (mirrored rows, not boxes)      |
| Pass 5  (Design Sys) | 5/10 → 8/10 (no bronze, blue or pink)       |
| Pass 6  (Responsive) | 4/10 → 8/10 (desktop right column, rows     |
|                      | read as one sentence)                       |
| Pass 7  (Decisions)  | 2 resolved (benches, sheet), 0 deferred     |
+--------------------------------------------------------------------+
| NOT in scope         | written (3 items)                           |
| What already exists  | written                                     |
| TODOS.md updates     | 0 (the Improvement Backlog is used)         |
| Approved Mockups     | 0 (loop step 3, Design)                     |
| Decisions made       | 15                                          |
| Decisions deferred   | 0                                           |
| Overall design score | 3/10 → 8/10                                 |
+====================================================================+
```

**Journey:** Sunday 11 am, projected (the strip grown with PROJ) → 1-7 pm live, scrolling the rows with the score pinned (calm, in control) → a glance at Around the league → Monday 9 pm, "Kelce needs 7.7 to win" (nervous, one thing to watch) → Tuesday, "Won by 68.4" (closure). From any screen, tapping the strip opens Matchup.

**NOT in scope:** a players-left count (owner: the rows tell it); a big-days shelf (owner: the rows show who is scoring); a Home-style win gauge (owner chose the grown strip instead); visual mockups (loop step 3).

**What already exists:** the score strip (ADR-112, `web/src/components/shell/header.tsx`); `MatchupOut` with live points, the game clock, `has_ball`, `remaining_fraction` and the win outlook; the projected total that counts time left (`views.projected_points`); every matchup of the week stored in `matchups`; the player sheet and the unscored-rules line from the Lineup step; `Gate` states and the shared banners.

### Implementation Tasks (Matchup)
- [x] **M1 (P1)**: the strip's grown mode on Matchup (avatars, names, records, big scores, proj lines, Volt split bar with the win chance or "Won by"), shrinking to the slim strip on scroll, pinned; no animation under reduced motion; remove `MatchupBoard`, `ScoreHero`, `MY_COLOR`/`OPP_COLOR`. Files: `web/src/components/shell/header.tsx`, `web/src/components/matchup.tsx`, `web/src/app/(app)/matchup/page.tsx`.
- [x] **M2 (P1)**: tapping the strip opens Matchup on every screen (on Matchup: scroll to top), with its screen-reader label.
- [x] **M3 (P1)**: mirrored plain head-to-head rows with the leader in bold and the other muted (all bold since ADR-149), live/Final/BYE states, each half opening the player sheet, one sentence per row for screen readers.
- [x] **M4 (P1)**: the "needs 7.7 to win" line (one helper with unit tests for each wording: user only, opponent only, one each, two on one side, settled).
- [x] **M5 (P1)**: API: both benches on each side of `MatchupOut`; folded Benches section. Then export OpenAPI and regenerate the client.
- [x] **M6 (P1)**: API: list the week's matchups, and the matchup view for any pair in the league; Around the league rows; opening another matchup with "Back to my matchup"; desktop right column with the league list and the player sheet.
- [x] **M7 (P2)**: states: no opponent (one line, Around the league leads), the clock-down banner, the unscored-rules line.
- [ ] **M8 (P2)**: confirm on a live Sunday that the projected final never reads below the live score (U-07), else fix.
- Verify: unit tests per state, API tests for the new endpoints, E2E at 390/360/320 px and 1280 px, axe in both themes.

### Unresolved Decisions
None: every Matchup shape decision is made; they are recorded as ADRs in step 2.

## GSTACK REVIEW REPORT
Written by the design-review tool for step 4 on 2026-12-17, before Matchup was built. Accuracy's review (2026-12-21) is in its [spec](../Specs/Accuracy-Screen.md).

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 0 | — | — |
| Outside Review | `/plan-design-review` outside voices | Independent 2nd opinion | 3 | skipped | skipped (Codex not installed) |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 0 | — | — |
| Design Review | `/plan-design-review` | UI/UX gaps | 3 | clean | Matchup: score 3/10 → 8/10, 15 decisions |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** design phase, not run for Matchup (Codex not installed, as for steps 1 and 3); no outside review completed.
- **VERDICT:** Design Review clean for Matchup; eng review required before build.

NO UNRESOLVED DECISIONS
