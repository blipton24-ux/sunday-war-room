---
title: "ADR-082: Start/sit with the chance he plays and lock timing: the 50% line, flex placement and the jam check"
date: 2026-12-01
tags: [adr, lineup, injuries, p4]
status: accepted
---
# ADR-082: Start/sit with the chance he plays and lock timing: the 50% line, flex placement and the jam check

## Context
[ADR-075](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md) builds the lineup on each player's shown "if he plays" number and gives every Questionable or Doubtful starter a named fallback, deciding on chance-weighted values only when the fallback's game locks before his status is due (90 minutes before his kickoff). Planning P4 step 10e, two gaps showed: a Doubtful player (18 points if he plays, 1% to play) would still be started, and a late-game Questionable starter can leave the manager **jammed**, with no eligible bench player still unlocked when his status comes out (a Monday-night receiver whose bench options all played Sunday).

## Decision
Owner, 2026-12-01, refining ADR-075:
- **The 50% line.** A player under 50% to play is ranked by his chance-weighted value, so he is benched by default, with a note: "if he is active, consider swapping him in". Players at 50% or more are ranked by the "if he plays" number.
- **Flex placement.** Among arrangements of the same starters (equal points), players who may not play and players in later games go to flex slots (FLEX, SUPER_FLEX, REC_FLEX, WRRB_FLEX): if he is ruled out late, more positions can replace him. It is a tie-break that never changes who starts or the lineup's points; when it moves a starter, the advice lists the move.
- **The jam check.** For each starter who may not play: at his status time, is there a bench player eligible for his slot whose game has not started (`lineup.fallback_still_open`, written by the owner)? Yes: "start him if active; if he is out, swap in X before <time>", X the best such player. No: the choice is made now on his chance-weighted value against the bench, and the advice says why.
- The advice is returned with the lineup (`LineupOut.questionable`, `LineupOut.moves`) in words, with each deadline in Eastern time; screens show it in step 10g.
- Later (P8, owner's idea): a notification when a Questionable starter's status is known ("active" or "out: swap in X now").

## Why
A manager's real problem with a Questionable player is not his average but being stuck: learning he is out when nobody is left to put in. Flex slots and earlier decisions are how experienced managers avoid that, and both can be decided exactly from kickoff times.

## Result
Built in P4 step 10e (2026-12-01): `app/model/lineup.py` (two passes of the existing exact assignment: the "if he plays" lineup, then again with jammed players at their chance-weighted value), tested on Sunday and Monday-night schedules. On the owner's roster with week-13 data (preview): Ladd McConkey (70%) placed in FLEX with "if he is out, swap in Jalen Coker before 11:30 AM ET Sun"; Rhamondre Stevenson (72%) with "swap in Tyler Allgeier before 2:55 PM ET Sun"; nobody jammed.

## Trade-offs accepted
Two runs of the optimizer instead of one (milliseconds). A tiny swap can be suggested for a negligible gain (backlog U-18).

**On screen (step 10g, 2026-12-01):** the Lineup card lists each advice line and each move ("Move McConkey to FLEX: if he is ruled out late, more positions can replace him there"); the player row's injury tag shows the chance he plays ("Q · 70%", `insights.injuryLabel`).

Related: [ADR-075](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md) · [ADR-068](ADR-068-P4-Questionable-Players-Projected-If-Playing.md) · [ADR-074](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md) · [ADR-081](ADR-081-P4-Going-Live-In-Shadow-Mode.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Improvement Backlog](../Build-Plan/Improvement-Backlog.md)
