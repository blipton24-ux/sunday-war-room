---
title: "ADR-089: ESPN's expected return date only ever makes a rest-of-season absence longer"
date: 2026-12-16
tags: [adr, p4, model, rest-of-season, injuries]
status: accepted
---
# ADR-089: ESPN's expected return date only ever makes a rest-of-season absence longer

## Context
Rest-of-season value ([ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md)) used a fixed rule for injuries: Questionable, Doubtful and Out cost the next game only; injured reserve, PUP and suspensions the next 4 weeks. [ADR-083](ADR-083-P4-Player-News-For-Every-Player-Archived.md) planned ESPN's structured `returnDate` for step 13. Real entries (2026-12-16) show it is useful for long injuries (a player on injured reserve after ankle surgery: 2027) but often just the next game, even for injured reserve, where it is a placeholder.

## Options considered
**The same example:** two players on injured reserve, one returning in 2027, one with ESPN's "next game" placeholder, from week 15.

| Option | Back in 2027 | "Next game" placeholder |
|---|---|---|
| **A: the date only makes an absence longer** | out for the rest of the season | out 4 weeks (the rule) |
| B: always trust the date | out for the rest of the season | back next week (overstated by 3 games) |
| C: trust it, injured reserve at least 4 weeks | out for the rest of the season | out 4 weeks |

## Decision
Owner, 2026-12-16: **A.** A remaining week counts as missed when his team's game that week (or the week's first game, on a bye) kicks off before ESPN's return date; those weeks are projected as out (`missed_weeks`, `rest_of_season._injury_for`), on top of the status rule, never instead of it. Only players with a listed status are affected. `return_dates_job` reads every team's injury list daily at 09:50 UTC, after the morning player list, and stores each injured player's newest date (`players.return_date`).

## Why
The date adds information only when it says longer than the rule; the placeholders all say shorter, and A ignores them without needing to tell the two apart. C behaves almost the same and needs a special case.

## Trade-offs accepted
A player designated to return early from injured reserve still counts 4 weeks out. A date ESPN later moves earlier keeps the rule's length.

## Result
`sources/espn_injuries.parse_entry` (`return_date`), `services/return_dates.py` (`refresh`, `weeks_missed`), `return_dates_job`, migration `7c3d9e2a1b50`, `model/rest_of_season._injury_for(..., missed)`, `services/projections.compute_rest_of_season`. First live run: 144 of 171 injured players have a date.

Related: [ADR-077](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md) · [ADR-083](ADR-083-P4-Player-News-For-Every-Player-Archived.md) · [P4 Build Plan](../Build-Plan/P4-Build-Plan.md) · [Decisions index](INDEX.md)
