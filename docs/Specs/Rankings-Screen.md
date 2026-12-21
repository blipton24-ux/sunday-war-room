---
title: "Rankings screen"
date: 2026-12-20
tags: [spec, p6, rankings]
---
# Rankings screen

## Purpose
Rankings answers "how good is this player compared with everyone else in my league?": every projected player in one list, ranked by rest-of-season value over the last starter ([ADR-090](../Decisions/ADR-090-P4-Rankings-Screen.md), [ADR-091](../Decisions/ADR-091-P4-Rankings-Value-On-An-S-Curve.md)). It is a reference list. Deciding what to do with a player belongs to Waivers and Trades ([ADR-146](../Decisions/ADR-146-P6-Rankings-Is-A-Reference-List.md)).

## Users
A manager weighing a trade offer ("is Jeanty worth Chase?"), checking where his own players stand, or looking for the best free agent before waivers run. On a phone in a spare minute, or on a desktop while researching a trade.

## Behaviour
- **Opens on the list**, with no call card above it, ranked by **Rest of season** ([ADR-146](../Decisions/ADR-146-P6-Rankings-Is-A-Reference-List.md)).
- **Rest of season / This week** switch: rest of season by the 0-100 value, this week by the week's projection (ADR-090).
- **Position filter**: All, QB, RB, WR, TE, Flex, K, DST; his position rank ("RB 2") is on every row.
- **Owner filter**: All, My team, Free agents ([ADR-147](../Decisions/ADR-147-P6-Rankings-Owner-Filter.md)). Ranks stay league-wide: a free agent ranked 41st overall reads 41 in the Free agents view too.
- **Search** by name ([ADR-148](../Decisions/ADR-148-P6-Rankings-Search.md)): typing narrows the list to names containing the text (accents ignored), each keeping its real rank; works together with the position and owner filters.
- **Each row**: rank with his position rank under it, photo, name, NFL team, fantasy owner ("Your team", the team's name, or "Free agent") and injury status, then the number: his value with his points a week over the last starter (rest of season), or Points (this week). Desktop adds Over and Weekly columns.
- **This week shows points scored** (owner, 2026-12-20): one Points column at the far right of every row, holding points scored once his game has started and the projection before it, with a small word under the number: "scored" (game over), "so far" (game live) or "proj". Rostered players' points come from the platform's matchup rows, as on Lineup and Matchup; free agents' from nflverse once published, so a free agent in a live game keeps his projection, labelled "proj". The order stays by projection.
- **Tapping a row opens the player sheet**; on desktop the sheet sits in the right column, as on Waivers.
- **Nothing is done for the user**: no adds or trades from this screen.

## Design
Approved 2026-12-20 ([ADR-151](../Decisions/ADR-151-P6-Rankings-Design.md); mockup `mockups/p6-rankings-final.html`).

- **Controls stay pinned** at the top: horizon, position, owner, search.
- **Tiers** (rest of season): 10-point value bands with a header each, "Tier 1" for 90-100, "Tier 2" for 80-89, down to "Tier 10", pinned under the controls while its rows scroll ([ADR-152](../Decisions/ADR-152-P6-Season-Grid-And-Value-Tiers.md); ADR-151's first rule, a new tier at every drop of 5, was replaced).
- **Your players** have a Volt edge.

## Edge cases
- Players not projected yet: "Projecting players" state (as today).
- Search with no match: "No player named …" with a Clear search button; the filters still show.
- Filters that leave nobody (My team + K in a league without kickers): "No players here" with a Clear filters button.
- About 750 players: shown 100 at a time with "Show more"; search and filters work on the whole list, not just the shown 100.

## Status
- **Shaped and decided** 2026-12-20 (ADR-146 to ADR-148), **designed** (ADR-151) and **built** the same day: `web/src/app/(app)/rankings/page.tsx`, `web/src/lib/rankings.ts`, `web/e2e/rankings.spec.ts`.
- **Reviewed and tested** 2026-12-20: filters and search survive the horizon switch; rows with no value no longer split a tier. 137 end-to-end and 243 web unit tests pass; seen at 390 and 1280 px in both themes.
- **Changed after the owner used it:** This week shows points scored or projected in one right-most column.
- **Shipped** 2026-12-21 (PR #11, merged into `main`).

Related: [UI Screens](UI-Screens.md) · [Waivers screen](Waivers-Screen.md) · [ADR-090](../Decisions/ADR-090-P4-Rankings-Screen.md) · [ADR-091](../Decisions/ADR-091-P4-Rankings-Value-On-An-S-Curve.md) · [ADR-151](../Decisions/ADR-151-P6-Rankings-Design.md) · [ADR-152](../Decisions/ADR-152-P6-Season-Grid-And-Value-Tiers.md) · [Player sheet](Player-Sheet.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
