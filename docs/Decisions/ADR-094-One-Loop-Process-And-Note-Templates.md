---
title: "ADR-094: One loop for every piece of work, and a template for every note"
date: 2026-12-17
tags: [adr, process, docs]
status: accepted
---
# ADR-094: One loop for every piece of work, and a template for every note

## Context
After P4 (93 ADRs, 18 build-plan notes) the vault had drifted. ADR sections came in different orders, build plans ranged from 32 to 177 lines with status paragraphs mixed into the steps, each report had its own layout, and specs had gone stale (Features by Phase still called P3 "next"; UI Screens described only P1). There was no template and no rule for which notes to update when work finished. Several new workflow tools had also been installed (gstack, pstack, Matt Pocock's skills, web-agent-testers, an Apple design skill), with overlapping commands for planning, review and shipping.

## Options considered
| Option | On the same example: "redo the Lineup page" | Upside | Downside |
|---|---|---|---|
| **One loop, one tool per step, note templates** | Shape (spec) → decide (ADRs) → design → build test-first → review → test on phones → ship → learn; each step names its tool and the note it updates | Same path every time; notes look alike; nothing is skipped | A short fix still walks the steps (most are quick) |
| Keep working case by case | Whatever the session picks | No overhead | The drift that prompted this continues |
| Adopt one tool's full workflow (gstack or pstack) | That tool's own planning, review and ship commands | Ready-made | Its routing and defaults compete with the owner-decides rule ([ADR-003](ADR-003-Documentation-Standard.md)) and with the vault as the record |

## Decision
Every piece of work follows the loop in [The loop](../Process.md): Shape, Decide, Design (screens only), Build, Review, Test, Ship, Learn, with one named tool per step and a "done means" checklist that includes updating the notes. Every note follows a template in [Templates](../Templates/INDEX.md) (ADR, spec, reference, phase plan, report, concept) and keeps its sections in order. Generated reports get the report shape from the scripts that write them (`app/scripts/report_shape.py`). Tools kept: Frontend Design, Apple design, web-agent-testers, dataviz, gstack (core and design pack), Matt Pocock's skills, the Karpathy guidelines, obsidian-notes and the learning skills. pstack and the egm reviewers are switched off; gstack's own ship and review commands are not used, so each step has one way to do it.

## Why
- One path means each step happens every time, including the easy-to-skip ones (browser checks, note updates).
- Templates make notes readable side by side: the same question is always in the same place.
- Choosing one tool per step removes the overlap the new tools brought (three reviewers, two test-first skills).

## Trade-offs accepted
Some installed gstack skills go unused.

## Result
On 2026-12-17 the whole vault was converted: all 89 ADRs, 18 concepts, 9 specs, the four phase plans, the phase outline, the backlog, verification gaps, CI and the nine generated reports. Text was only moved and re-headed, checked note by note for lost words; an old note keeps a section it never had out rather than having one written after the fact. The stale specs and the home page were brought up to date.

Related: [The loop](../Process.md) · [Templates](../Templates/INDEX.md) · [ADR-003](ADR-003-Documentation-Standard.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [Decisions index](INDEX.md)
