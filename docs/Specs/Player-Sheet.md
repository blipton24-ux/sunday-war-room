---
title: "Player sheet"
date: 2026-12-20
tags: [spec, p6, player-sheet]
---
# Player sheet

## Purpose
The player sheet answers "what do I need to know about this player?" in one place, over whatever screen the player was tapped on ([ADR-098](../Decisions/ADR-098-P6-Player-Sheet.md)): this week's projection and range, why, his season, who he plays next and how much he plays.

## Users
A manager on any screen (Lineup, Matchup, Waivers, Rankings, Trades) who taps a player to decide whether to start, add, trade or keep him.

## Behaviour
- Opens over the current screen on a phone (swipe down or Close to return); on desktop it fills the right column.
- **Card**: in his NFL team's color, his position rank large in the background, photo, name, team and position, then Rank, Value and Owner ([ADR-150](../Decisions/ADR-150-P6-Player-Sheet-Design.md)).
- **Projection**: the number large, with only the game ("vs CHI, Sun 1:00") and the change from his usual ("▲ 1.6 over his usual") beside it; then the bad day to big day range bar. Once his game starts the number is his points so far ("so far, projected 20.0"), then his score when it's final ([ADR-153](../Decisions/ADR-153-P6-Best-Add-Falls-Back-To-Bench.md)).
- **Why**: each reason on one line with its points.
- **Season** (ADR-152): 18 squares, 3 rows of 6, one per NFL week. Played weeks show the opponent and his points in his team's color, darker for a bigger game. This week ("Now", outlined) turns into a played square with his points so far once his game starts ([ADR-154](../Decisions/ADR-154-P6-Empty-Spots-And-Live-Season-Square.md)); before that, it and later weeks show the opponent, his projection and Easy, Fair or Tough: green when the defense is in the easiest third against his position, amber the middle third, red the toughest third. Byes say Bye, missed games Out. Then games, points, points a game and his rank at his position this season.
- **How much he plays**: snaps, carries, targets and red zone touches a game over his last 3 games, each with its change from his season.
- **News** and **What these numbers mean**, as today.

## Design
Approved 2026-12-20 after two rounds ([ADR-150](../Decisions/ADR-150-P6-Player-Sheet-Design.md); mockup `mockups/p6-player-sheet-final.html`, earlier rounds `p6-player-sheet.html` and `p6-player-sheet-r2.html`).

![Player sheet, phone, light and dark](../screenshots/p6-player-sheet-final.png)

## Edge cases
- Kicker or defense: no usage tiles; the Season grid still shows the matchups.
- Bye this week: the projection area says "On bye this week"; the Season grid shows Bye on this week.
- Rookie or late signing: the grid starts at his first game (his bye still shows).
- Player on no fantasy team: Owner reads "Free agent".
- No data yet for a section: that section is left out, not shown empty.

## Status
Designed 2026-12-20 (ADR-150). Built 2026-12-20 on branch `p6-rankings`: the player endpoint returns `season` (every game, bye week, rank at his position, Coming up with Easy/Fair/Tough, usage), replacing `recent_games` (`api/app/services/player_sheet.py`); the sheet draws the card, season grid, tiles and usage (`web/src/components/player/player-sheet.tsx`, `web/src/lib/player-season.ts`). 805 API, 237 web unit and 131 E2E tests pass; seen in a browser on the test stack at 390 and 1280 px in both themes. Reviewed 2026-12-20: his games are found by id (another position in nflverse no longer hides them), weeks whose stats are not loaded are left out instead of shown as missed. Open: V-67, V-68. Changed 2026-12-20 (ADR-152): one 18-week Season grid replaces This season and Coming up; Why keeps only the left arrow. Next: Ship.

Related: [ADR-098](../Decisions/ADR-098-P6-Player-Sheet.md) · [ADR-127](../Decisions/ADR-127-P6-Player-Sheet-Built-With-Lineup.md) · [ADR-150](../Decisions/ADR-150-P6-Player-Sheet-Design.md) · [Rankings screen](Rankings-Screen.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
