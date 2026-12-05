---
title: "ADR-083: Player news: this week's note for every player, the injury note for long injuries, archived and shown only"
date: 2026-12-01
tags: [adr, news, injuries, data-source, p4]
status: accepted
---
# ADR-083: Player news: this week's note for every player, the injury note for long injuries, archived and shown only

## Context
[ADR-069](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md) decided that ESPN's per-player news is shown beside an injured player's projection and is never a model input. Planning P4 step 10f (2026-12-01) found:
- ESPN's *injury* feed (read in step 10d) misses most practice notes; the per-player **news** feed (`site.api.espn.com/apis/fantasy/v2/games/ffl/news/players?playerId=`) has them. Its items are typed: **Rotowire** items are short player notes; "Media" and "Story" items are articles.
- Notes on **healthy** players carry next-week opportunity, read on the owner's roster: "Bam Knight didn't log a snap… Allgeier took advantage, season high in touches", "took a back seat to D'Andre Swift in terms of volume", "slated to take his first extended snaps alongside Richardson".
- A long injury is not written about every week: De'Von Achane's newest note is from September ("lost for the season"), Jaxson Dart's too ("done for the 2026 regular season").
- There is no archive of past notes, so a note-based model input could not be graded on past seasons ([ADR-061](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)).

## Decision
Owner, 2026-12-01:
- **Every player** a followed league projects (rosters and waiver pools) gets a news line, not only injured ones.
- **Which note:** the newest Rotowire note since his team's last game ("this week"); otherwise, if he is injured, the newest note since his current injury began, shown with its date; otherwise none. The injury began at his team's game in the week before his unbroken run of weekly injury listings (report status Out, Doubtful or Questionable, or a reserve list) started; a missing week is skipped only when it is his team's bye.
- **How notes are used:** shown (with a "news this week" marker, step 10g); **archived**, every note kept, so after a season notes can be tested as a model input (backlog M-37); not a projection input now; long injuries' return dates for rest-of-season value come from ESPN's structured `returnDate` in step 13, not from parsing text; explaining notes ("why is Allgeier up this week?") is the P5 assistant's job.

## Why
The opportunity in a healthy player's note is what a manager wants beside the number; the injury fallback keeps the one note that matters for a long injury; archiving costs little and is the only way to ever test notes properly.

## Result
Built in P4 step 10f (2026-12-01): `app/sources/espn_news.py`, table `player_news` (the archive, keyed by ESPN's item id), `app/services/news.py` (`refresh`, `injury_run_start`, `pick_note` written by the owner, `week_news`), `news_job` every 3 hours, `PlayerLine.news`. First real refresh: 701 players, 6,196 notes, no failures, 12 seconds. The owner's roster for week 13: this week's note for everyone who played in week 12; Achane (Sep 28), Dart (Sep 30) and Henderson (Nov 14) show their injury notes. A healthy player's headline is usually the stat line, and the opportunity context sits in the story, so the screen shows the headline with the story a tap away (step 10g).

## Trade-offs accepted
About one ESPN request per projected player every three hours (undocumented endpoint, like the scoreboard). A player with an injury status missing locally (the daily player list not refreshed) gets no injury fallback until it is.

**On screen (step 10g, 2026-12-01):** a dot on the row for news this week; the opened row shows the note's date and headline, "Read more" for the story, and the last practice on the official report (`PlayerLine.practice`: this week's, or last week's before Wednesday).

Related: [ADR-069](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md) · [ADR-074](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md) · [ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md) · [ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
