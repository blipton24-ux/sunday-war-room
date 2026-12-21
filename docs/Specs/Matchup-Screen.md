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

- **The strip grows into the scoreboard** (owner, shape review 2026-12-17; amends ADR-112 for Matchup only): on Matchup the shell's score strip opens into the full scoreboard: each team's avatar, name and record, both scores large, "proj 124.6" under each, and the Volt split bar with the win chance ("61%"). Scrolling into the rows shrinks it back to the normal slim strip, pinned at the top, so the live score never leaves the screen and never shows twice. The page's own scoreboard card (`MatchupBoard`) and its "Projected to win" ring go (backlog U-21). Colors (owner, shape review 2026-12-17): the split bar is Volt for the user's share and `line` grey for the opponent's, as in the slim strip; a team with no picture shows initials in `text` on `raised`; the old blue and pink team colors (`MY_COLOR`, `OPP_COLOR`) go. The owner's first idea, a Home-style win gauge, was weighed against this and not used: the win chance lives in the strip.
- **Order**: the grown strip (with the league name and the week switcher in its top line, 2026-12-18), then the starters head to head under a header line naming each side, then Benches (folded), then the unscored-rules line, then Around the league.
- **Head to head** (owner, shape review 2026-12-17): mirrored plain rows, one per starting slot, a 1 px `line` under each, no boxes (ADR-102). Left: the user's player ("J. Chase · CIN") and his number; centre: the slot tag; right: the opponent's number and player ("G. Wilson · NYJ"). Small avatars from about 420 px wide; on a phone, initial and last name. A player in a game shows points so far with the clock ("8.2 · 3rd 4:12"); Final shows "31.4 Final"; upcoming shows the projection and kickoff; bye shows BYE. Every number, scored or projected, is bold `text`; finished scores are Volt; no leader styling (owner, 2026-12-20, [ADR-149](../Decisions/ADR-149-P6-Matchup-All-Numbers-Bold.md); replaces leader bold, other muted).
- **Benches** (owner, shape review 2026-12-17): a folded section under the head to head, closed by default, "Benches · You 22.0 · Them 14.5" (points so far, or projected before kickoff); tapping opens both benches as mirrored rows like the starters. Bench points never count toward the score or the win chance. IR and taxi players are not listed. Both benches come with the matchup response.
- **Projected final while games are live** (backlog U-07): counts live points plus the projection for the time left in each game (`views.projected_points`, P2 live). To confirm on a live Sunday; if it holds, U-07 moves to Done.
- **Tapping the strip opens Matchup** (owner, shape review 2026-12-17; a shell change on every screen): tapping the scores in the strip on any screen opens Matchup; on Matchup, tapping the slim strip scrolls to the top and grows it again. The logo still goes Home. Screen readers hear "Matchup: you 84.2, Riverside 71.0, 61% to win".
- **What it comes down to** (owner, shape review 2026-12-17): when at most two starters are left to play across both teams, the grown strip shows one line under the split bar: "Kelce needs 7.7 to win" (only the user's player left), "Pacheco needs 7.7 to beat you" (only theirs), "Kelce vs Pacheco: you need 4.1 more than him" (one each), "Kelce and Rice need 7.7 together" (two on one side), and once it's settled, "Kelce did it: up 2.3". The number is the points gap against the live scores and updates with them.
- **No players-left count** (owner, shape review 2026-12-17): the strip shows no "5 left" count; each row's live, Final or kickoff label tells it.
- **No big-days part** (owner, shape review 2026-12-17): no Top performers shelf or line; the head-to-head rows already show who is scoring. The `TopPerformers` poster shelf is removed from the app.
- **Around the league** (owner, shape review 2026-12-17; backlog U-08): under the user's rows, one plain row per other matchup of the week: "Office Guy 102.3 – 98.1 Pat's Team · LIVE · 58%". Tapping a row opens that matchup in the same layout (the strip grows to their scoreboard, their starters head to head) with a "Back to my matchup" link. Built on `GET /leagues/{id}/scoreboard` and the matchup endpoint's `team_id` ([API](API.md)).
- **Tapping a player** (owner, shape review 2026-12-17): every player on Matchup, the user's, the opponent's and those in other matchups, opens the shared player sheet (ADR-098, built in the Lineup step); the sheet has no START/SIT advice, so it reads the same for anyone's player.
- **Unscored rules** (backlog U-03): the same muted line as Lineup, "Not counted: 2 of your league's scoring rules", tapping it lists them; hidden when every rule is scored.
- **A finished week** (owner, shape review 2026-12-17): the result sits in the grown strip: FINAL tag, both scores, "proj 141.0" under each, and "Won by 68.4" (or "Lost by 12.1", "Tied") where the win chance was; no separate result line; rows show final points.

## Design
Approved 2026-12-18 ([ADR-134](../Decisions/ADR-134-P6-Matchup-Design.md); mockup `mockups/p6-matchup-final.html`, first round with three looks in `mockups/p6-matchup.html`).

- **The grown scoreboard**: V2 box score: the top line holds the logo, the league name, LIVE / PROJ / FINAL and the week switcher at the far right; then one line per team (avatar, name, record and projection, the score large on the right, the trailing score muted); then the Volt bar with "61% to win", and on the last nights the "needs" line.
- **Phone**: the rows start right under the scoreboard, opening with a header line naming each side; no page title block on Matchup. Scrolled, the slim strip stays pinned.
- **Desktop**: the box score spans the whole top of the main area; the rows show player photos and full names; Around the league in the right column has the same header line, so both cards start level.
- **Around the league**: each game's win chance on the favored team's line.
- **Rows in clean cards**: plain cards like Home and Lineup (1 px border, no shadow, no grey band); side names as a plain heading line inside the card; the slot as quiet text in the centre; every number bold, finished scores in Volt, the kickoff time under a projection ([ADR-149](../Decisions/ADR-149-P6-Matchup-All-Numbers-Bold.md), which replaced "leader bold, projections grey"). A card-free box score was previewed; the owner kept cards so the screens match.
- **The shrink on scroll** (owner, 2026-12-18): the grown box score sits over the rows and its height follows the scroll one to one, so its bottom edge stays on the first row. Over the middle of the way the box score fades out, then the slim strip fades in and settles 8 px up into place, never both at once. Let go part way and it settles fully open (under half) or fully slim. Tapping the slim strip scrolls back to the top. Only the fades are drawn by the app; the movement is the user's own scroll, so reduced motion only turns the settle into a jump.

![Matchup, phone, Sunday live, light](../screenshots/p6-matchup-phone-live-light.png)
![Matchup, phone, Sunday live, dark](../screenshots/p6-matchup-phone-live-dark.png)
![Matchup, desktop, light](../screenshots/p6-matchup-desktop-light.png)

Other screenshots: [half way through the shrink](../screenshots/p6-matchup-phone-collapsing-light.png) ([dark](../screenshots/p6-matchup-phone-collapsing-dark.png)), [scrolled, benches open](../screenshots/p6-matchup-phone-scrolled-light.png), [before kickoff](../screenshots/p6-matchup-phone-before-kickoff-light.png), [Monday night](../screenshots/p6-matchup-phone-monday-light.png), [finished week](../screenshots/p6-matchup-phone-final-light.png), [playoff bye](../screenshots/p6-matchup-phone-bye-light.png), [another matchup](../screenshots/p6-matchup-phone-other-matchup-light.png), [player sheet](../screenshots/p6-matchup-phone-sheet-light.png), [desktop dark](../screenshots/p6-matchup-desktop-dark.png), [scrolled dark](../screenshots/p6-matchup-phone-scrolled-dark.png), [before kickoff dark](../screenshots/p6-matchup-phone-before-kickoff-dark.png), [Monday dark](../screenshots/p6-matchup-phone-monday-dark.png), [finished dark](../screenshots/p6-matchup-phone-final-dark.png), [bye dark](../screenshots/p6-matchup-phone-bye-dark.png), [another matchup dark](../screenshots/p6-matchup-phone-other-matchup-dark.png), [sheet dark](../screenshots/p6-matchup-phone-sheet-dark.png).

**Design check** (`apple-design`, measured in the browser, 2026-12-18): every text pair passes in both themes (muted text 6.4:1 light, 6.3:1 dark; "Won by" 5.4:1 light, 8.9:1 dark; slot tags 6.9:1 or better); every tap target is at least 44 px in all three looks and both themes. Fixed in the mockup: the Volt bar fill on the light track (1.0:1) gets a `brand-ink` outline (4.9:1), the same fix as the Lineup range band (the slim strip's bar got the same outline in the build, backlog U-28); V3's scores use proportional figures (ADR-116) and the names no longer cut off. Left for the owner: the team chip (9.9 px) and LIVE tag (9.9 px) are under the 11 pt minimum (backlog U-24).

Agreed in the shape review, 2026-12-17 (the title block in this sketch was removed by ADR-134; the week switcher moved into the scoreboard):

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

- **Desktop** (owner, shape review 2026-12-17): the strip grows and shrinks as on the phone; the main column holds the head to head; the right column (ADR-104) shows Around the league, always in view. Clicking a player opens his sheet in the right column, with Close bringing the league list back.
- **Desktop frame** (owner, 2026-12-20, [ADR-153](../Decisions/ADR-153-P6-Best-Add-Falls-Back-To-Bench.md)): on desktop the scoreboard stays put: the page fills the window and the box score and the right column (the league, or an open player's panel) each scroll on their own, ending at the bottom of the window.
- **Accessibility**: each row reads as one sentence ("WR: Ja'Marr Chase 31.4, final, against Garrett Wilson 8.2, 3rd quarter 4:12"); each half of a row is its own tap target of at least 44 px and opens that player's sheet; live points are not announced on every change, only when a row is focused (as on Lineup); under reduced motion the strip changes size without animating (ADR-105).
- **States**: loading, error, offline and "isn't here yet" from the shared parts (ADR-099, ADR-115); before kickoff the grown strip shows projected totals with PROJ (ADR-112); Around the league is hidden when there are no other matchups.

## Edge cases
- No opponent this week (a playoff bye, knocked out, preseason) (owner, shape review 2026-12-17): one plain line, "No game for you this week: first-round bye", then Around the league leads the page; the strip stays slim with the user's projected total (ADR-112); no rows of the user's own players.
- A starter on bye or Out: his line shows BYE or OUT and 0.
- Game clocks unavailable (`clock_source: kickoff_estimate`) (owner, shape review 2026-12-17): the shared muted banner (ADR-115) once above the rows, "Game clocks are down: time left is estimated. Scores are live."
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
