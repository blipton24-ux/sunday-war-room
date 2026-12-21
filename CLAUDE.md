# CLAUDE.md

Guidance for Claude Code when working in `FFCC/`.

## What this is

**No Huddle** (formerly Sunday War Room, ADR-106; the folder keeps its old working name, FFCC): a public,
multi-tenant fantasy football web app (PWA). Visual reference:
`mockups/p1-screens-v3.html` (ADR-032), being replaced in P6 by `DESIGN.md` and the
Design System spec (ADR-103). Built fresh; earlier fantasy-football projects are
prior art only, and nothing is copied from them without the owner approving
that specific reuse (ADR-002).

## The vault is the source of truth

`docs/` is an Obsidian vault holding every decision, spec and concept note.
Read `docs/README.md` first, then the relevant ADRs in `docs/Decisions/`
and specs in `docs/Specs/` before changing anything. **The owner makes every
decision.** If work needs a choice the vault does not already settle, follow
ADR-003: explain the options in plain language, show a concrete side-by-side
example, recommend one, ask, and record the answer as a new ADR.

## The loop (ADR-094)

Every piece of work follows `docs/Process.md`: Shape → Decide → Design (screens) → Build →
Review → Test → Ship → Learn, one named tool per step, and it is not done until its notes are
updated. Every new note starts from a template in `docs/Templates/` and keeps its sections in
order. The owner starts a run with "loop: <the work>"; say which step you are on at each step.

## Public vs private (ADR-027)

This repo is public. Public notes give **engineering reasons only**. Anything
personal (goals, study notes, practice material) goes in
`docs/Private/`, which is git-ignored. Public notes never link into
`docs/Private/`. Personal working preferences live in `CLAUDE.local.md`
(git-ignored).

## Vault conventions

Relative markdown links (no wikilinks), no spaces in file names, frontmatter
(`title`, `date`, `tags`), every note ends with a `Related:` line. Lint with
the `obsidian-notes` skill after editing.

## Improvement backlog

`docs/Build-Plan/Improvement-Backlog.md` is the running list of things to improve later
(projection model, UI, platform). **Whenever you notice a gap, a weak measurement or a
shortcut, add a row** with its evidence and priority instead of leaving it in chat; when an item
ships, move it to Done. It lists improvements, not decisions: anything that needs a choice still
follows ADR-003.

`docs/Build-Plan/Verification-Gaps.md` lists things that are **built but not yet seen working**
(no browser check, no real credentials). Add a row whenever something ships unwatched; move it
to Verified when it's tested.

## Status

As of 2026-12-21 (the vault's [README](docs/README.md) and [P6 Build Plan](docs/Build-Plan/P6-Build-Plan.md) are the live status; this is only the short version).

- **Built and merged into `main`:** P1-P4. Sleeper and ESPN (private leagues too, with Fernet-encrypted cookies), lineup optimizer, matchup with live scores, waivers, trades, and an XGBoost projection model (2.1.0, every position) that predicts each stat and scores it with the league's own rules. Details: [Projection Model](docs/Specs/Projection-Model.md).
- **P6, the UI/UX overhaul (before P5, ADR-095), in progress** on `p6-*` branches. Merged: brand and shell, Home, Lineup, Matchup, Waivers, Rankings, the player sheet. Accuracy is decided (ADR-155 to ADR-159) and its lineup-call saving is in PR #12; Trades is deferred by the owner; Settings, sign-in and onboarding are not redone. Then P5 (AI assistant), P7 (Yahoo), P8 (deploy and push alerts). **Nothing is deployed yet.**
- **Open checks:** the real-league and live-game checks are listed in [Verification Gaps](docs/Build-Plan/Verification-Gaps.md); week 16 (from Thursday 2026-12-24) is the next live test.
- **`main` is protected on GitHub** (2026-12-21): a pull request, and green CI (API, Web, Docker images, End-to-end), is required to merge; no force pushes or deletions.
- **Running it:** `docker compose up --build`, web on port 3000 (the owner's `.env` uses 3100 because another app has 3000). **Windows Smart App Control can block XGBoost: run model work and tests in the `ml` Docker service** (`docker compose --profile tools run --rm ml ...`, see `api/README.md`). Run `mypy` there before pushing. Local tooling: `python -m uv`. In `web/`, never run bare `prettier` (use `--print-width 120`).
- **Never commit** real ESPN responses or cookies (the repo is public): scrub first.
- **Names:** the app is No Huddle; the repo and folder keep `sunday-war-room` and `FFCC/` until launch (ADR-106, backlog P-30, P-34).

Backend change workflow: edit the API, then `python -m app.scripts.export_openapi` and
`npm run generate:api` (in `web/`), and commit `api/openapi.json` and the generated client together.

## Design System
Read DESIGN.md before visual or UI work: it defines the fonts, colors, spacing, and
aesthetic direction (P6, ADR-103 and ADR-107 to ADR-110). Ask the user before departing from it.
When reviewing or QA-ing UI, flag code that does not match DESIGN.md.
