---
title: "How work gets done: the loop"
date: 2026-12-17
tags: [process, index]
aliases: [Process, The Loop]
---
# How work gets done: the loop

Every piece of work (one screen, one feature, one fix) goes through the same eight steps, with one tool per step. Decisions and specs stay in this vault, and every note is written from a [template](Templates/INDEX.md), so notes look alike and stay readable. Decided in [ADR-094](Decisions/ADR-094-One-Loop-Process-And-Note-Templates.md).

## The loop

| # | Step | What happens | Tool | Leaves in the vault |
|---|---|---|---|---|
| 1 | **Shape** | What it is for, who uses it, what "done" looks like | `/plan-eng-review` (gstack); `/plan-design-review` for screens | The **spec** note, created or updated ([Spec template](Templates/Spec-Template.md)) |
| 2 | **Decide** | Every real choice: plain explanation, each option with a concrete example, a recommendation, then the owner picks ([ADR-003](Decisions/ADR-003-Documentation-Standard.md)) | Claude, in the chat (no tool) | One **ADR** per choice ([ADR template](Templates/ADR-Template.md)) |
| 3 | **Design** (screens only) | Plan the look, build it, check it against Apple's guidelines with real numbers (contrast, tap size) | `frontend-design`, `apple-design`; `/design-review` (gstack) on the running page | The spec's **Design** section, with screenshots in `screenshots/` |
| 4 | **Build** | Tests first, then code, in small steps that each end green | `tdd` (Matt Pocock), `karpathy-guidelines` | Code and tests |
| 5 | **Review** | The change checked for bugs, then for anything to simplify | `/code-review`, then `/simplify` (built in); `/security-review` when auth, credentials or user data change | Fixes in the code |
| 6 | **Test** | All tests and CI green; the feature seen working in a browser; screens tried on phones | `/qa` (gstack); `/web-agent-testers:test-site http://localhost:3100` | [Verification Gaps](Build-Plan/Verification-Gaps.md): anything not yet seen working |
| 7 | **Ship** | Commit, push, CI green, merge when the phase is done | git and `gh` | The phase plan's status line; [Improvement Backlog](Build-Plan/Improvement-Backlog.md) items moved to Done |
| 8 | **Learn** (end of each phase) | A walkthrough of how the new code works, then a short quiz | `codebase-to-course`, `codequiz`, `antivibe` | A **Concept** note when a new idea came up ([Concept template](Templates/Concept-Template.md)) |

When something breaks along the way: `diagnosing-bugs` (Matt Pocock).

## Running it

To start: say **"loop: \<the work\>"**, for example "loop: redo the Lineup page". Claude then says which step it is on at each step, and stops at step 2 for every decision. For the first few runs Claude also reminds you of the next step and what you will be asked.

For Design, start a clickable mockup from `mockups/_starter.html` (the app's colors, a phone and a desktop frame). `mockups/tools/check-mockup.mjs` then measures it: tap sizes, contrast, sideways scroll, console errors, reduced motion and color tokens (how to run it: `mockups/tools/README.md`).

A step can be short. A one-line fix skips Design and may have no decision, but it still gets Review and Test, and its notes are still updated.

## Done means

A piece of work is done when all of these hold:

- [ ] The spec says what was built (Status section updated)
- [ ] Every choice made has an ADR, listed in the [Decisions index](Decisions/INDEX.md)
- [ ] Tests pass locally and CI is green
- [ ] Seen working in a browser, or listed in Verification Gaps
- [ ] The phase plan's status line is current; finished backlog items are in Done
- [ ] Every new or changed note follows its template and passes the vault lint

## Which tool, when

Tools used in the loop are above. The rest, and when they are worth it:

| Tool | Use it when |
|---|---|
| `dataviz` | Building any chart (Accuracy, Rankings, win odds) |
| `/design-consultation` (gstack) | Setting up or redoing the whole design system: colors, type, spacing |
| `/design-shotgun` (gstack) | Comparing several looks for one screen side by side before picking one |
| `/design-taste` (gstack) | Measuring a reference app or screenshot into colors, fonts and spacing |
| `/design-html`, `/design-motion` (gstack) | Turning an approved mockup into HTML; animating one element |
| `/careful`, `/freeze`, `/unfreeze` (gstack) | Extra warnings before risky commands; keeping edits inside one folder for a session |
| `obsidian-notes` | Linting the vault after notes change (always, as part of Done) |
| `/office-hours`, `/plan-ceo-review`, `/autoplan` (gstack) | Rarely: a brand-new product idea, or a plan whose scope itself is in doubt |
| `/gstack-ship`, `/review` (gstack) | Not used: shipping and review use the built-in tools above, so there is one way to do each |

## How notes are written

- Start from the [template](Templates/INDEX.md) for the note type (ADR, spec, reference, phase plan, report, concept), and keep its sections in its order. Leave a section out only when the template says it is optional. Reports written by scripts get their shape from the script.
- Plain words first, then the detail. Real numbers over adjectives ("290 of 293 games", not "almost all").
- Absolute dates (2026-12-17), never "yesterday" or "next week".
- Relative markdown links, no spaces in file names, frontmatter (`title`, `date`, `tags`), and a `Related:` line at the end.
- Public notes give engineering reasons only; anything personal goes in `Private/`.

Related: [Home](README.md) · [Templates](Templates/INDEX.md) · [ADR-094](Decisions/ADR-094-One-Loop-Process-And-Note-Templates.md) · [ADR-003](Decisions/ADR-003-Documentation-Standard.md)
