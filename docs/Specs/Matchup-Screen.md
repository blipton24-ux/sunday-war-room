---
title: "Matchup screen"
date: 2026-12-17
tags: [spec, p6, matchup]
---
# Matchup screen

## Purpose
Matchup answers "am I winning this week, and who is doing it?" for one league: the user's team against this week's opponent, player against player, before kickoff (projected) and during the games (live). It is the screen for glancing at on Sunday afternoon; lineup changes stay on Lineup.

## Users
A manager on Sunday between 1 pm and 8 pm, at a bar or a stadium on a phone with weak signal, glancing at who is winning and which players are still to play; the same manager on Monday night when one game decides the week; and on a weekday, looking ahead at next week's opponent or back at a finished week with the week switcher.

## Behaviour
- **The strip grows into the scoreboard** ([ADR-129](../Decisions/ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md)): on Matchup the shell's score strip opens into the full board. Its top line holds LIVE, PROJ or FINAL and the week switcher; then one line per team with its picture (or initials), name, record and projection ("6–3, proj 124.6") and the score large, the trailing score muted; then the Volt bar with "61% to win" and the opponent's share. Scrolling shrinks it to the slim strip, pinned at the top, so the score never leaves the screen and never shows twice.
- **Order**: the scoreboard, the starters head to head, Benches (folded), the unscored-rules line, Around the league (in the right column on desktop).
- **Head to head** ([ADR-131](../Decisions/ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md)): one mirrored row per starting slot, his player on the left, the slot in the middle, the opponent's on the right, under a line naming each side. Phones show an initial and last name; wider cards add photos, then full names. A dot marks a player whose team has the ball.
- **Each number** by game state: points so far with the clock under it ("8.2", "3rd 4:12"), a finished score in Volt with "Final", a projection with the kickoff time, or BYE. Every number is bold, whichever side leads ([ADR-149](../Decisions/ADR-149-P6-Matchup-All-Numbers-Bold.md)). Live numbers update every 45 seconds.
- **Benches**: folded, "Benches  You 22.0, Riverside 14.5", marked "(projected)" before any game starts; opens to mirrored rows. Bench points never count toward the score or the win chance. IR and taxi players are not listed.
- **Projected totals during games** count live points plus the projection for the time left in each game, so they should never read below the live score (still to confirm on a live Sunday, V-59).
- **What it comes down to** ([ADR-133](../Decisions/ADR-133-P6-Matchup-Live-Lines.md)): with at most two starters left across both teams, one line under the bar: "Kelce needs 7.7 to win", "Pacheco needs 7.7 to beat you", "Kelce vs Pacheco: you need 4.1 more than him", "Kelce and Rice need 7.7 together", and once settled, "Kelce did it: up 2.3". It follows the live scores. Today it shows only while one of the starters is actually playing, so not in the hours before Monday's kickoff (backlog U-35).
- **A finished week**: FINAL, both scores, and "Won by 68.4", "Lost by 12.1" or "Tied" where the win chance was.
- **Around the league** ([ADR-132](../Decisions/ADR-132-P6-Matchup-Around-The-League.md)): every other matchup of the week, two lines each, with both scores and the win chance on the favored team's line. Tapping one opens it in this same layout, with "Back to my matchup".
- **Tapping the strip opens Matchup** from any screen ([ADR-130](../Decisions/ADR-130-P6-Tapping-The-Strip-Opens-Matchup.md)); on Matchup it scrolls back to the top. The logo still goes Home. Screen readers hear "Matchup: You 84.2 Riverside 71.0 LIVE 61% to win".
- **Tapping any player**, on either side or in another matchup, opens the [player sheet](Player-Sheet.md).
- **Unscored rules**: the same muted line as Lineup, "Not counted: 2 of your league's scoring rules"; hidden when every rule is scored.
- **Left out on purpose**: a "5 left" count and a list of top performers. The rows already show both.

## Design
Approved 2026-12-18 ([ADR-134](../Decisions/ADR-134-P6-Matchup-Design.md); mockup `mockups/p6-matchup-final.html`, first round with three looks in `mockups/p6-matchup.html`).

- **The grown scoreboard**: V2 box score: the top line holds the logo (phone), LIVE / PROJ / FINAL and the week switcher at the far right (the league name in the mockup left with ADR-145); then one line per team (avatar, name, record and projection, the score large on the right, the trailing score muted); then the Volt bar with "61% to win", and on the last nights the "needs" line.
- **Phone**: the rows start right under the scoreboard, opening with a header line naming each side; no page title block on Matchup. Scrolled, the slim strip stays pinned.
- **Desktop**: the box score spans the whole top of the main area with the two teams side by side; the rows show player photos and full names; Around the league in the right column has the same header line, so both cards start level.
- **Around the league**: each game's win chance on the favored team's line.
- **Rows in clean cards**: plain cards like Home and Lineup (1 px border, no shadow, no grey band); side names as a plain heading line inside the card; the slot as quiet text in the centre; every number bold, finished scores in Volt, the kickoff time under a projection ([ADR-149](../Decisions/ADR-149-P6-Matchup-All-Numbers-Bold.md), which replaced "leader bold, projections grey"). A card-free box score was previewed; the owner kept cards so the screens match.
- **The shrink on scroll** (owner, 2026-12-18): the grown box score sits over the rows and its height follows the scroll one to one, so its bottom edge stays on the first row. Over the middle of the way the box score fades out, then the slim strip fades in and settles 8 px up into place, never both at once. Let go part way and it settles fully open (under half) or fully slim. Tapping the slim strip scrolls back to the top. Only the fades are drawn by the app; the movement is the user's own scroll, so reduced motion only turns the settle into a jump.

![Matchup, phone, Sunday live, light](../screenshots/p6-matchup-phone-live-light.png)
![Matchup, phone, Sunday live, dark](../screenshots/p6-matchup-phone-live-dark.png)
![Matchup, desktop, light](../screenshots/p6-matchup-desktop-light.png)

Other screenshots: [half way through the shrink](../screenshots/p6-matchup-phone-collapsing-light.png) ([dark](../screenshots/p6-matchup-phone-collapsing-dark.png)), [scrolled, benches open](../screenshots/p6-matchup-phone-scrolled-light.png), [before kickoff](../screenshots/p6-matchup-phone-before-kickoff-light.png), [Monday night](../screenshots/p6-matchup-phone-monday-light.png), [finished week](../screenshots/p6-matchup-phone-final-light.png), [playoff bye](../screenshots/p6-matchup-phone-bye-light.png), [another matchup](../screenshots/p6-matchup-phone-other-matchup-light.png), [player sheet](../screenshots/p6-matchup-phone-sheet-light.png), [desktop dark](../screenshots/p6-matchup-desktop-dark.png), [scrolled dark](../screenshots/p6-matchup-phone-scrolled-dark.png), [before kickoff dark](../screenshots/p6-matchup-phone-before-kickoff-dark.png), [Monday dark](../screenshots/p6-matchup-phone-monday-dark.png), [finished dark](../screenshots/p6-matchup-phone-final-dark.png), [bye dark](../screenshots/p6-matchup-phone-bye-dark.png), [another matchup dark](../screenshots/p6-matchup-phone-other-matchup-dark.png), [sheet dark](../screenshots/p6-matchup-phone-sheet-dark.png).

**Design check** (`apple-design`, measured in the browser, 2026-12-18): every text pair passes in both themes (muted text 6.4:1 light, 6.3:1 dark; "Won by" 5.4:1 light, 8.9:1 dark; slot tags 6.9:1 or better); every tap target is at least 44 px in all three looks and both themes. Fixed in the mockup: the Volt bar fill on the light track (1.0:1) gets a `brand-ink` outline (4.9:1), the same fix as the Lineup range band (the slim strip's bar got the same outline in the build, backlog U-28); V3's scores use proportional figures (ADR-116) and the names no longer cut off. Left for the owner: the team chip (9.9 px) and LIVE tag (9.9 px) are under the 11 pt minimum (backlog U-24).

The first sketch, from the shape review of 2026-12-17 (kept as history: ADR-134 removed the title block and moved the week switcher into the scoreboard):

```
PHONE (390 px), 2:40 pm                DESKTOP (≥ 1024 px)
┌─────────────────────────┐            ┌──────┬─────────────────────────────────────┐
│ GROWN STRIP             │            │ side │ GROWN STRIP (shrinks on scroll)     │
│ (You)  LIVE   (Riverside)│            │ bar  ├──────────────────────┬──────────────┤
│ 84.2           71.0     │            │      │ Matchup  ‹ Wk 14 ›   │ Around the   │
│ proj 124.6  proj 118.2  │            │      │ head-to-head rows    │ league       │
│ ████████Volt░░░░ 61%    │            │      │ benches (folded)     │ (player      │
│ (Kelce needs 7.7 to win)│            │      │ unscored line        │  sheet when  │
├─────────────────────────┤            │      │                      │  a player is │
│ Matchup     ‹ Wk 14 ›   │            │      │                      │  clicked)    │
│ league name             │            └──────┴──────────────────────┴──────────────┘
│ [clock banner if down]  │
│ Chase 31.4 WR 8.2 Wilson│
│ … one row per slot      │
│ Benches · 22.0 · 14.5 › │
│ Not counted: 2 rules ›  │
│ Around the league       │
│ Office Guy 102.3–98.1 … │
│ tabs                    │
└─────────────────────────┘
```

- **Desktop** ([ADR-104](../Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md), [ADR-153](../Decisions/ADR-153-P6-Best-Add-Falls-Back-To-Bench.md)): the scoreboard stays open and put. The rows on the left and Around the league on the right scroll on their own, each ending at the bottom of the window. Clicking a player opens his sheet in the right column; Close brings the league list back.
- **Accessibility**: each row reads as one sentence ("WR: Ja'Marr Chase 31.4, final, against Garrett Wilson 8.2, live, 3rd 4:12"); each half of a row is its own tap target of at least 44 px and opens that player's sheet; live points are not announced on every change, only when a row is focused (as on Lineup); under reduced motion the strip changes size without animating (ADR-105).
- **States**: loading, error, offline and "isn't here yet" from the shared parts (ADR-099, ADR-115); before kickoff the grown strip shows projected totals with PROJ (ADR-112); Around the league is hidden when there are no other matchups.

## Edge cases
- No opponent this week (a playoff bye, knocked out, preseason): one plain line, "No game for you this week.", then Around the league; the strip stays slim, with his own total and "Bye week"; no rows of his own players.
- A starter on bye shows BYE. A starter who is Out shows a projection of 0.0 with no word for it (backlog U-35).
- Game clocks unavailable (`clock_source: kickoff_estimate`): one muted banner above the rows, "Game clocks are down: time left is estimated. Scores are live."
- An empty starting spot: "Nobody in this spot" with a dashed circle on that side, everyone else in his own slot ([ADR-154](../Decisions/ADR-154-P6-Empty-Spots-And-Live-Season-Square.md)).
- Benches of different sizes: paired by position order; the longer side's extra players sit opposite an empty cell.
- Viewing another matchup: the strip grows to that pair's scoreboard; "Back to my matchup" returns, and changing the week returns to the user's own matchup.
- A league needing reconnect (expired ESPN cookies): the shared Reconnect state.
- Offline at the stadium: last data kept with "as of" (ADR-100).

## Status
- **Shaped and decided** 2026-12-17 (15 owner decisions, ADR-129 to ADR-133). **Designed** 2026-12-18 (ADR-134).
- **Built** 2026-12-19: the API gained both benches, `team_id` for any pair and `GET /leagues/{id}/scoreboard`; the strip is `web/src/components/shell/grown-strip.tsx`.
- **Shipped** 2026-12-19 (PR #6, merged into `main`).
- **Changed 2026-12-20** (PR #11, merged 2026-12-21): every number bold (ADR-149), the desktop frame (ADR-153), empty starting spots and one slot order for every league (ADR-154).
- **Not yet seen for real:** a live Sunday, including the projected final never reading below the live score (V-59, backlog U-07); the shrink on a real phone (V-58); Monday night and bye weeks (V-63); a screen reader (V-64). See [Verification Gaps](../Build-Plan/Verification-Gaps.md).

Related: [ADR-134](../Decisions/ADR-134-P6-Matchup-Design.md) · [ADR-129](../Decisions/ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md) · [ADR-130](../Decisions/ADR-130-P6-Tapping-The-Strip-Opens-Matchup.md) · [ADR-131](../Decisions/ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md) · [ADR-132](../Decisions/ADR-132-P6-Matchup-Around-The-League.md) · [ADR-133](../Decisions/ADR-133-P6-Matchup-Live-Lines.md) · [Lineup screen](Lineup-Screen.md) · [Home screen](Home-Screen.md) · [UI Screens](UI-Screens.md) · [Design System](Design-System.md) · [ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md) · [ADR-121](../Decisions/ADR-121-P6-Home-Design.md) · [ADR-098](../Decisions/ADR-098-P6-Player-Sheet.md) · [ADR-100](../Decisions/ADR-100-P6-Offline-Keeps-Data-While-Open.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
