---
title: "No Huddle Home"
date: 2026-11-08
tags: [index, home]
aliases: [Home, 00 Home]
---
# No Huddle · Home

The source of truth for every decision, spec and explanation behind No Huddle (formerly Sunday War Room, [ADR-106](Decisions/ADR-106-P6-Name-No-Huddle.md)). No code lives here. Start with the Product Vision, then skim the Decisions.

**Status (2026-12-21):**
- **Built and merged into `main`:** P1-P4 (Sleeper, waivers and trades, live game day, ESPN, and a machine-learning projection model, 2.1.0, for every position).
- **In progress: P6, the UI/UX overhaul**, phone-first, before P5 ([ADR-095](Decisions/ADR-095-P6-UI-Before-P5.md)). Merged: the brand and shell, Home, Lineup, Matchup, Waivers, Rankings and the player sheet. Now: Accuracy, built as a wall of posters with the lineup calls first (ADR-160), in review; saving the calls it grades is merged (PR #12). Left: Trades (waiting on what it should do), Settings, sign-in and onboarding ([P6 Build Plan](Build-Plan/P6-Build-Plan.md)).
- **After that:** P5 AI assistant + strategy tendencies, P7 Yahoo, P8 deploy + push alerts. Nothing is deployed yet; the app runs locally.

All work follows [the loop](Process.md) ([ADR-094](Decisions/ADR-094-One-Loop-Process-And-Note-Templates.md)).

## Start here
- [Product Vision](Specs/Product-Vision.md): what No Huddle is, who it's for, its principles
- [Features by Phase](Specs/Features-by-Phase.md): P1–P8 scope
- [Architecture](Specs/Architecture.md): the five services and how a request flows
- [P6 Build Plan](Build-Plan/P6-Build-Plan.md): what is being built right now, screen by screen
- [The loop](Process.md): how every piece of work is planned, decided, built, reviewed, tested, shipped and learned, and which tool each step uses

## Sections
- [Decisions](Decisions/INDEX.md): 148 ADRs (ADR-001 to ADR-159), one per choice, with options and trade-offs
- [Concepts](Concepts/INDEX.md): plain-language explainers for every technology used
- [Specs](Specs/INDEX.md): vision, features, architecture, data model, API, projection model, design system, one spec per P6 screen, non-goals, open questions
- [Build Plan](Build-Plan/INDEX.md): build plans P1-P4 and P6, [CI](Build-Plan/CI.md), [Verification Gaps](Build-Plan/Verification-Gaps.md), model reports; [phases outline](Build-Plan/P2-P8-Outline.md) (P2-P8); [Improvement Backlog](Build-Plan/Improvement-Backlog.md) of things to improve later
- [Templates](Templates/INDEX.md): the starting point for every new note (ADR, spec, phase plan, report, concept)
- [Lessons from Old Projects](Lessons-from-Old-Projects.md): what the earlier fantasy apps taught, and what No Huddle does differently

## Stack in one table
| Layer | Choice | ADR |
|---|---|---|
| Frontend | Next.js + React + TypeScript, Tailwind + shadcn/ui, PWA | [012](Decisions/ADR-012-Frontend-NextJS.md), [010](Decisions/ADR-010-PWA.md) |
| Backend | Python FastAPI (API server + ARQ worker) | [013](Decisions/ADR-013-Backend-FastAPI.md) |
| API | REST `/api/v1` + OpenAPI-generated TS client | [014](Decisions/ADR-014-API-REST-OpenAPI.md) |
| Database | PostgreSQL + pgvector, SQLAlchemy, Alembic | [015](Decisions/ADR-015-Database-PostgreSQL.md) |
| Ingestion | Redis job queue (ARQ), scheduled + on-demand | [016](Decisions/ADR-016-Ingestion-Job-Queue.md) |
| Auth | Better Auth: Google + magic links; API reached through the web server | [035](Decisions/ADR-035-Auth-Better-Auth.md), [036](Decisions/ADR-036-API-Access-Through-Web-Server.md) |
| Projections | XGBoost predicts the stats, each league's scoring turns them into points | [060](Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md), [088](Decisions/ADR-088-P4-Kickers-And-Defenses-2-1-0.md) |
| AI (P5, planned) | Claude tool-using agent + news RAG | [018](Decisions/ADR-018-AI-Agent-With-RAG.md) |
| Quality | pytest, Vitest, Playwright | [019](Decisions/ADR-019-Testing.md) |
| Ops | Docker Compose, GitHub Actions CI/CD, container platform (P8) | [020](Decisions/ADR-020-Docker-Compose.md), [021](Decisions/ADR-021-GitHub-CICD.md), [022](Decisions/ADR-022-Hosting-Container-Platform.md) |
| Design | `DESIGN.md` (repo root): Volt brand color, Schibsted Grotesk + Source Sans 3, light or dark following the phone, score strip and four tabs | [103](Decisions/ADR-103-P6-DESIGN-md-Holds-The-Tokens.md), [107](Decisions/ADR-107-P6-Brand-Color-Volt.md), [101](Decisions/ADR-101-P6-Theme-Follows-The-Phone.md), [112](Decisions/ADR-112-P6-App-Shell-Score-Strip.md) |

## How decisions get made
The owner makes every decision. For each one: plain-language explanation → concrete side-by-side using the same example from the app → comparison table → recommendation → owner chooses → recorded as an ADR ([ADR-003](Decisions/ADR-003-Documentation-Standard.md)). Unresolved items: [Open Questions](Specs/Open-Questions.md).
