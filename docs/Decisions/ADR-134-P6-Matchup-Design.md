---
title: "ADR-134: Matchup design: the box score, rows right under it"
date: 2026-12-18
tags: [adr, matchup, p6]
status: accepted
---
# ADR-134: Matchup design: the box score, rows right under it

> Amended 2026-12-20 by [ADR-149](ADR-149-P6-Matchup-All-Numbers-Bold.md): every number is bold, finished scores in Volt. The box score and layout stand.

## Context
ADR-129 settled that the strip grows into Matchup's scoreboard, but not how the grown scoreboard looks. The first mockups (`mockups/p6-matchup.html`, 2026-12-18) showed three looks across every state. Seen on the screen, the page title block ("Matchup", the league name, "Starters") left too much space between the scoreboard and the players, and with the teams stacked it was hard to tell which side of the rows was whose.

## Options considered
| Option | What happens, on the same example (Sunday 2:40 pm, Gridiron Gang 55.5, Riverside 37.0, 61%) | Upside | Downside |
|---|---|---|---|
| **V1 Face-off** | The teams side by side, 55.5 and 37.0 large under each | The classic "us against them" | Tallest; long names cut on small phones |
| **V2 Box score** | One line per team (avatar, name, record and projection, score large on the right; the trailing score muted), the Volt bar and "61% to win" under them | Long names fit; the muted trailing score follows the rows' rule | No side-by-side "versus" |
| **V3 Chance first** | "61%" as the largest number, both scores beside it | Answers "will I win?" first | Least room for names |

## Decision
**V2 Box score**, with the owner's changes (2026-12-18):
- **Rows right under the scoreboard**: on Matchup the page title block goes. The league name and the week switcher (‹ Week 14 ›) sit in the scoreboard's top line, the week switcher at the far right, beside LIVE, PROJ or FINAL.
- **Each side named**: the rows open with a header line, "Gridiron Gang *you*" on the left and "Riverside" on the right.
- **Desktop**: the box score spans the whole top of the main area; Around the league has the same header line, so the two cards start level; the rows have room for player photos and full names ("Jordan Love" against "Jalen Hurts").
- **Around the league**: each game's win chance sits on the favored team's line ("Office Guy 102.3 58%"), so it is clear whose chance it is.
- **The leader in a row** compares points scored once either game has started (an upcoming player counts as 0); before both games, the projections. A live 14.2 is never shown trailing a projected 21.3.
- **The rows in clean cards** (owner asked for a cleaner, more professional look, 2026-12-18): the head to head, Benches and Around the league sit in plain cards like Home and Lineup (surface, 1 px `line` border, 10 px radius, no shadow). Inside, the side names are a plain heading line with a 1 px `line` under it, no grey band. The slot is quiet `text-muted` text in the centre ("QB"), not a colored pill. Points scored are solid (the leader bold, the other muted); projections are light grey in regular weight with only the kickoff time under them ("21.3 / 4:25 pm"), so a guess never looks like a score (*replaced 2026-12-20 by [ADR-149](ADR-149-P6-Matchup-All-Numbers-Bold.md): every score and projection bold*). A card-free box score was tried and previewed on Home and Lineup too; the owner kept cards for now, so all three screens match.
- **The shrink on scroll** (owner, 2026-12-18): the grown box score sits over the rows and its height follows the scroll one to one, so its bottom edge stays on the first row. Over the middle of the way the box score fades out, then the slim strip fades in and settles 8 px up into place, never both at once. Let go part way and it settles fully open (under half) or fully slim. Tapping the slim strip scrolls back to the top. Only the fades are drawn by the app; the movement is the user's own scroll, so reduced motion only turns the settle into a jump.
- **The Volt bar fill** has a `brand-ink` outline, since Volt on the light track is 1.0:1 (the slim strip's bar got the same outline in the build, backlog U-28).

## Why
- The owner's pick (2026-12-18) after comparing V2 and V3 in the browser; V2 fits long team names and reads the same way as the rows.
- The changes put the players next to the score that they make up, and label the sides where the eye needs it.

## Trade-offs accepted
Matchup has no page title; the tab bar, the sidebar and the scoreboard's own top line say where you are. This differs from Home and Lineup (ADR-112's title row under the strip) on this one screen. The team chip and LIVE tag stay under 11 pt (backlog U-24).

Related: [Matchup screen](../Specs/Matchup-Screen.md) · [ADR-129](ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md) · [ADR-131](ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md) · [ADR-132](ADR-132-P6-Matchup-Around-The-League.md) · [ADR-112](ADR-112-P6-App-Shell-Score-Strip.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) · [Decisions index](INDEX.md)
