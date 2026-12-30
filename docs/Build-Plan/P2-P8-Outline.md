---
title: "Later Phases Outline (P2–P8)"
date: 2026-11-08
tags: [build-plan]
---
# Phases 2–8 — outline

## Purpose
Each phase gets its own detailed plan, owner decisions and build after the previous phase is done ([ADR-026](../Decisions/ADR-026-Execution-Order.md)). Order after P2: [ADR-049](../Decisions/ADR-049-Phases-Reordered-ESPN-First.md), amended by [ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md). P6 ran before P5 ([ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md)). P6 is closed and P5 is widened to Strategy ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)).

| Phase | State (2026-12-28) |
|---|---|
| P2, P3, P4 | Built and merged |
| P6 | Closed; everything built is merged |
| **P5** | **Next**: the floating glass tab bar merged (PR #17); playoff odds built |
| P7, then P8 | Not started, in that order |

## P2 — Waivers, trades, live game day (done)
Built 2026-11-10: [P2 Build Plan](P2-Build-Plan.md). Push alerts moved to P8 and model upgrades to P4.

## P3 — ESPN (done)
Merged 2026-11-14: [P3 Build Plan](P3-Build-Plan.md) ([ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md) access, [ADR-052](../Decisions/ADR-052-Credential-Encryption.md) encryption, [ADR-053](../Decisions/ADR-053-ESPN-Client-Own-Code.md) client). Yahoo moved to P7 ([ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md)). Still open: the checks on a real private league (Verification Gaps V-36 to V-42).

## P4 — Improved model projections (done)
Merged 2026-12-17, model 2.1.0 live: [P4 Build Plan](P4-Build-Plan.md) ([ADR-060](../Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md), [ADR-061](../Decisions/ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)). A machine-learning model: XGBoost predicts each player's stats (targets, carries, catch rate, yards, touchdowns), and each league's scoring turns them into points. It also covers kickers, defenses and rest of season. IDP and keeper or dynasty value stayed out.

## P5 — Strategy (next)
In seven parts: playoff odds, the Strategy screen, trades, season-long waivers, the move builder, tendencies and track record, then the AI chat. Plan: [P5 Build Plan](P5-Build-Plan.md). Notes for the last two parts:
- Decide: news sources, embedding provider, daily message limit ([Open Questions](../Specs/Open-Questions.md) #9-11).
- News ingestion + chunking + embeddings into pgvector; news badges on players. ESPN's Rotowire notes are already fetched and archived for every projected player since P4 step 10f ([ADR-083](../Decisions/ADR-083-P4-Player-News-For-Every-Player-Archived.md)): the assistant explains them ("why is Allgeier up this week?").
- Agent loop in FastAPI: Claude via the Anthropic API with read-only tools (matchup, projections, waivers, trades, `search_news`); streaming responses to the Ask button on every screen ([ADR-170](../Decisions/ADR-170-P5-Ask-Button-On-Every-Screen.md)).
- Guardrails: quote verification, per-user limits, usage tracking, eval set of example questions with expected tool calls.
- **Strategy tendencies** (new scope): decide what a manager's tendencies are measured from, where badges and nudges appear, and whether anything is reused from earlier projects (ADR-002).

## P6 — UI/UX overhaul (closed 2026-12-28)
Plan and progress: [P6 Build Plan](P6-Build-Plan.md). Ran before P5, phone-first; every screen goes through [the loop](../Process.md) and gets its own spec ([UI Screens](../Specs/UI-Screens.md)).
- **Done:** the No Huddle brand, theme and shell ([Design System](../Specs/Design-System.md)), Home, Lineup, Matchup, Waivers, Rankings, the player sheet, Accuracy (merged 2026-12-22) and Settings (merged 2026-12-24).
- **Moved:** Trades, the playoff simulation and chat readiness to P5; sign-in and onboarding to P8.
- Accessibility stays at WCAG 2.1 AA ([ADR-041](../Decisions/ADR-041-Accessibility-Standard.md)); end-to-end tests are updated with each screen.

## P7 — Yahoo
- Yahoo adapter: OAuth flow + token refresh (tokens stored with the P3 encryption, [ADR-052](../Decisions/ADR-052-Credential-Encryption.md)); Yahoo scoring coverage.
- Needs a Yahoo developer app, an https redirect address and a Yahoo league to verify against, which is why it sits next to deployment ([ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md)). Goal: only a new adapter and an OAuth flow, because P3 made the rest platform-neutral.

## P8 — Deploy + push alerts
Moved here from P1 step 16 ([ADR-042](../Decisions/ADR-042-Deploy-As-Phase-5.md); P8 since ADR-050), the last phase.
- Sign in and Onboarding redone (from P6 step 11, with U-37), before anyone other than the owner uses the app ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)).
- Push alerts: VAPID keys, `push_subscriptions`, `send_push_alerts` job (starter ruled OUT, close matchup late, big swing), iPhone install prompt.
- Re-decide the platform and domain against current prices ([Open Questions](../Specs/Open-Questions.md) #1–2); verify pgvector support on whatever hosts Postgres.
- Staging deploy first, then production; `deploy.yml` on merge to main (migrate, then roll out); HTTPS; backups with a tested restore.
- Production Google OAuth and Resend domain; trusted proxy header for rate limits (P-13); worker health check (P-10).
- Close the deploy-dependent Verification Gaps (V-18, V-23, V-25, V-26, V-30) and P-07 (sign-in in an installed iPhone app).
- Clear the name No Huddle (domain, trademark, app stores), then rename the repo (P-30); check ESPN's terms for player photos (U-06).
- README with the live URL and screenshots; round out remaining backlog items.

Related: [P1 Build Plan](P1-Build-Plan.md) · [Features by Phase](../Specs/Features-by-Phase.md)
