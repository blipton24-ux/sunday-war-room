---
title: "ADR-159: Accuracy for new leagues: past-season results, and past weeks filled in on connect"
date: 2026-12-21
tags: [adr, p6, ui, accuracy]
status: accepted
---
# ADR-159: Accuracy for new leagues: past-season results, and past weeks filled in on connect

## Context
The screen is empty for everyone before week 1 is graded, and for anyone who connects a league mid-season, because past weeks are filled in by a script run by hand (`python -m app.scripts.look_2026 --backfill`) for leagues already followed.

## Options considered
**The same example:** someone connects a new league in week 10.

| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Message only | "First grades after week 10" | Tiny | No answer to "can I trust these numbers?" |
| Message and past seasons | The message, plus "2022-2025: missed by 5.5, a season-average guess 6.0" | An answer on day one, also in September | A different measure from the weekly numbers, so it needs a line saying so |
| Fill in on connect | Weeks 1-9 appear soon after connecting | The best mid-season | Nothing to show in September; the most work |
| **The last two together** | Past-season results until the weeks are filled in | Covers both cases | Both pieces to build |

## Decision
Owner, 2026-12-21: **both, built and shipped with this screen**, rather than after it. The walk-forward models are trained once and saved; connecting a league only turns their predicted stats into points with its scoring.

## Why
Training does not depend on the league, only the last step does, so filling in should be quick for each league (not yet timed). Leagues with the same scoring already share projections.

## Trade-offs accepted
A larger change to review. The past-season line covers startable players in half PPR, without kickers, defenses or games cut short by injury, and says so.

## Result
Built 2026-12-21 (`api/app/services/past_weeks.py`): after a league sync the worker queues `fill_in_past_weeks_job`, which projects every finished week its scoring has no rows for with the newest saved training that saw only earlier games, then grades them. The trainings are made once a season with `python -m app.scripts.trainings past-weeks` (four on 2026, about 8 minutes). On a copy of the real database, a league's weeks 1 to 14 deleted and refilled came back in 105 seconds, every row present and 0.3 points from the old hand-run backfill on average (no lean); one lineup call flipped (12–3 became 11–4), so leagues already followed keep their rows. Before week 1 the screen shows the 2022 to 2025 result ([ADR-160](ADR-160-P6-Accuracy-Poster-Wall.md)).

Related: [Accuracy screen](../Specs/Accuracy-Screen.md) · [ADR-155](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md) · [ADR-158](ADR-158-P6-Accuracy-Weeks-And-Model-Version.md) · [ML Evaluation Report](../Build-Plan/ML-Evaluation-Report.md) · [Decisions index](INDEX.md)
