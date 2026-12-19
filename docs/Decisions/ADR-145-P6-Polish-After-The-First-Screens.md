---
title: "ADR-145: P6 polish after Lineup, Matchup and Waivers"
date: 2026-12-19
tags: [adr, design, p6]
status: accepted
---
# ADR-145: P6 polish after Lineup, Matchup and Waivers

## Context
After Lineup, Matchup and Waivers shipped, the owner used them on their real leagues and listed fixes: player cards without a position rank or value, a past week (week 11) that would not load, a cramped selected row on Matchup, a Waivers list longer than needed with only one Add button, the league name repeated under every page title, middle dots still in several screens, a wordy "You're set" line, and finished scores that don't stand out.

## Options considered
| Question | Option | What happens, on the owner's week 15 | Chosen |
|---|---|---|---|
| "Top 3 in each spot" | **A** per list | The Chargers as the call, then 3 lineup adds and 3 bench upgrades | ✔ |
| | **B** per position | Up to 3 QBs, 3 RBs, 3 WRs, 3 TEs, 3 K and 3 D/ST: 15+ rows | |
| Add button on every waiver row | **A** a text button under the row | "Add on ESPN ↗" under each row, rows about 30px taller | |
| | **B** a compact column | A small "Add" button at the right of each row, rows keep their height | ✔ |
| Which scores turn Volt | **A** final only | Caleb Williams's 16.9 in week 14 is Volt; a live score keeps its clock | ✔ |
| | **B** final and live | Every player who has kicked off | |
| Rank and value on waiver rows | **A** rank by the name, a Value column | "Jaydon Blue RB12", columns Scores, Adds, Value | ✔ |
| | **B** in words on the second line | "RB12, value 64. Drop Matt Gay, add now." | |

## Decision
- **Player sheet:** shows his position rank and value from Rankings (rest of season, ADR-090, ADR-091). The dashed line on the last-5 chart is the average of the games shown, not this week's projection.
- **Past weeks:** every sync fills in any past week with no stored roster, not just last week.
- **Matchup rows:** a larger, cleaner tap area, with space between the selected-row line and the projection.
- **Finished scores** are Volt (the darker Volt, `brand-ink`, in light mode); live scores are unchanged.
- **Waivers:** opens on This Week (amends ADR-140); the switch reads "Rest of Season" and "This Week" (title case, small words lower case); at most 3 rows per list; every row has a compact Add button that opens the platform; rows show the position rank by the name and a Value column.
- **Page titles** no longer repeat the league name; it stays where it tells leagues apart (the sidebar, the More menu, Home's league cards).
- **No middle dots** anywhere in the app's text (ADR-142, backlog U-31).
- **"You're set"** says one short line, such as "131.0 projected, 55% to win".

## Why
- Rank and value answer "how good is he" in the sheet without opening Rankings.
- A past week the app missed should still be there when the owner looks back.
- Three rows per list keep Waivers to one screen; anything further down is in Rankings.
- Numbers in columns and plain sentences are the app's rules (ADR-142).

## Trade-offs accepted
Rank and value are rest-of-season numbers even when the sheet shows this week's projection. Value is not shown for a player Rankings does not list. The four-column waiver row is checked at 360 px.

## Built (2026-12-19)
- Rank and value come from the Rankings response the web app already fetches (`useRankValues`), so the API did not change.
- Each league records the last past week it synced after that week ended (`leagues.final_through_week`, migration `3f8a6d2c4e17`). Every sync fetches each past week after that one, plus last week again for late stat corrections. A week the worker never saw, or saw only mid-Sunday, is filled in on the next sync. A first sync, and every league that existed before this change, fetches the whole season once. The /code-review found that checking for stored roster rows instead would keep a mid-Sunday week stale and fetch empty weeks forever.
- The Waivers list rows put the Add link beside the row's button, not inside it, so each is its own tap target. Phones under 480 px drop the avatar and let a long name wrap to two lines rather than cut it off.
- Not yet seen on a real league: V-65, V-66.

Related: [ADR-140](ADR-140-P6-Waivers-Leads-With-One-Call.md) · [ADR-142](ADR-142-P6-No-Middle-Dots.md) · [ADR-143](ADR-143-P6-Waivers-Design.md) · [ADR-090](ADR-090-P4-Rankings-Screen.md) · [ADR-091](ADR-091-P4-Rankings-Value-On-An-S-Curve.md) · [Decisions index](INDEX.md)
