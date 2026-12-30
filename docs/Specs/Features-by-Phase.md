---
title: "Features by Phase"
date: 2026-11-08
tags: [spec, product, planning]
---
# Features by Phase

## Purpose
Phasing: [ADR-009](../Decisions/ADR-009-Phasing.md). Each phase ships working and passing CI. Order after P2 ([ADR-049](../Decisions/ADR-049-Phases-Reordered-ESPN-First.md), [ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md), [ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md), [ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)): P3 ESPN, P4 improved model, P6 UI/UX overhaul (closed 2026-12-28), **P5 Strategy (next)**, P7 Yahoo, P8 deploy + push alerts. The numbers stay.

## P1 — Sleeper MVP
Built 2026-11-09; the deploy moved to P8. This is what P1 shipped. P6 has since redone Home, Lineup and Matchup, and the 2.1.0 model replaced v1 (P4).
- **Accounts:** sign in with Google or an email magic link; profile; sign out; delete account.
- **Connect Sleeper:** enter a Sleeper username → pick leagues for the current season → choose "my team" in each.
- **League switcher** for users in several leagues.
- **Sync:** on connect, hourly, and a "Refresh" button (queued job, "updated N min ago").
- **Projection model v1** from nflverse, scored with **each league's own scoring settings** ([Projection Model](Projection-Model.md)).
- **Lineup (start/sit):** recommended optimal lineup vs. current, swap suggestions, each player's projection with factors and an 80% range.
- **Matchup:** scoreboard with a **Projected to win** panel (winner, projected final, win chance) and starters side by side; scores as of last sync.
- **Home:** titled with the current week; matchup score header, Heads-up alerts (starter on bye/OUT, questionable, booming), "Fix my lineup", accuracy card.
- **PWA:** installable; dark-first theme with a light toggle; bottom tabs with a More menu.
- **Accuracy page (lightweight):** how No Huddle's frozen projections compared to actual results in past weeks.

## P2 — Waivers, trades, live game day (built 2026-11-10)
- **Waivers** ([ADR-047](../Decisions/ADR-047-Waivers-Value-Added.md)): free agents ranked by value added to *your* best lineup, rest of season or this week; suggested drop; waiver status under the league's rules; FAAB bid range.
- **Trade analyzer** ([ADR-048](../Decisions/ADR-048-Trades-Lineup-Impact.md)): any two teams, judged by lineup impact; "best for me, still acceptable" suggestions with an adjustable limit.
- **Live game day** ([ADR-044](../Decisions/ADR-044-Live-Data-Sources.md), [ADR-045](../Decisions/ADR-045-Live-Delivery-Polling.md)): scores, player game status, live projected finals and win chance, re-fetched every 30–60 s while games are live.
- **Any league** ([ADR-046](../Decisions/ADR-046-Any-League-Settings.md)): every waiver type, roster format and scoring setup. Plan: [P2 Build Plan](../Build-Plan/P2-Build-Plan.md).

## P3 — ESPN (built, merged 2026-11-14)
Plan: [P3 Build Plan](../Build-Plan/P3-Build-Plan.md).
- **Connect by league link** ([ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md)): public leagues connect with no login; private leagues use a guided screen to paste the two ESPN cookies, after which the user's leagues are listed and their team preselected. Phones get an "email me a link to finish on a computer" button.
- **Encrypted credentials** ([ADR-052](../Decisions/ADR-052-Credential-Encryption.md)); expired cookies pause only that user's league and show a reconnect banner.
- **Our own ESPN client** ([ADR-053](../Decisions/ADR-053-ESPN-Client-Own-Code.md)) with ESPN's scoring rules (every rule scored or explicitly reported as unsupported); head-to-head points leagues.
- Every existing feature (lineup, matchup, waivers, trades, live) works on an ESPN league.

## P4 — Improved model projections (built, merged 2026-12-17)
A machine-learning projection model ([ADR-060](../Decisions/ADR-060-P4-Machine-Learning-Stats-Then-Score.md)): XGBoost predicts each player's stats from a table of signals known before kickoff (role, team volume, betting market, opponent, injuries and depth), and each league's own scoring turns them into points, with ranges and plain "why this number" factors. It ships only if it beats the current model on four held-out seasons and the current season's weeks ([ADR-061](../Decisions/ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md)). Plan: [P4 Build Plan](../Build-Plan/P4-Build-Plan.md). Shipped as model 2.1.0 for every position ([ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md), [ADR-088](../Decisions/ADR-088-P4-Kickers-And-Defenses-2-1-0.md)), with rest-of-season projections, ranges per projection band, player news, the chance a player plays, and a **Rankings** screen ([ADR-090](../Decisions/ADR-090-P4-Rankings-Screen.md)). IDP players and dynasty/keeper value are later.

## P5 — Strategy (next)
How do I win this season? Widened from "AI assistant + strategy tendencies" on 2026-12-28 ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)). In order: playoff odds, the Strategy screen, trades, season-long waivers, the move builder, tendencies and track record, then the AI chat. Plan: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md). The floating glass tab bar is merged (PR #17) and playoff odds (part 1) is built.

The assistant and tendencies, as scoped earlier:
- **Ask** (the AI chat, a button on every screen, [ADR-170](../Decisions/ADR-170-P5-Ask-Button-On-Every-Screen.md)): Claude agent with read-only tools over No Huddle data plus news search (RAG) ([ADR-018](../Decisions/ADR-018-AI-Agent-With-RAG.md)).
- News ingestion + embeddings (pgvector); news badges on players.
- Per-user daily message limit; conversation history.
- **Strategy tendencies** (new scope): a manager's habits shown as badges and nudges. What it measures and where it appears are decided in the P5 plan.

## P6 — UI/UX overhaul (closed 2026-12-28)
A full design pass over every screen, button and the theme, phone-first so a store app later needs no redesign ([ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md)). Each screen goes through [the loop](../Process.md), starting with its spec. Plan: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md).

| Part | What changes for the user | State (2026-12-28) |
|---|---|---|
| Brand and shell ([Design System](Design-System.md)) | New name, logo, colors and type; a score strip on every screen; four tabs; a desktop sidebar; the theme follows the phone | Merged 2026-12-19 |
| [Home](Home-Screen.md) | "Do I need to do anything?" across every league | Merged 2026-12-19 |
| [Lineup](Lineup-Screen.md) | The swaps to make first, a button to the platform, a check on return | Merged 2026-12-19 |
| [Matchup](Matchup-Screen.md) | A live box score that shrinks as you scroll; every other matchup in the league | Merged 2026-12-19 |
| [Waivers](Waivers-Screen.md) | One best add, then lineup and bench upgrades with who to drop | Merged 2026-12-19 |
| [Rankings](Rankings-Screen.md) | One list with tiers, an owner filter and search | Merged 2026-12-21 |
| [Player sheet](Player-Sheet.md) | Tap any player: projection, reasons, 18-week season grid, usage | Merged 2026-12-21 |
| [Accuracy](Accuracy-Screen.md) | How close the projections were, then how the lineup calls did | Merged 2026-12-22 (PR #15) |
| Trades | See P5 | Moved to P5 part 3 |
| [Settings](Settings-Screen.md) and the phone's More sheet | Leagues first, a docked panel on desktop, a grouped More sheet | Merged 2026-12-24 (PR #16) |
| Sign-in, onboarding | Restyled to match | Moved to P8 |
| Playoff chances | A season simulation behind Home's third gauge ([ADR-120](../Decisions/ADR-120-P6-Home-Rings.md)) | Moved to P5 part 1 |

## P7 — Yahoo
Yahoo adapter: OAuth "Sign in with Yahoo", token refresh (stored encrypted), Yahoo scoring coverage. Built right before deployment because Yahoo's sign-in needs an https return address and a real Yahoo league to verify against ([ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md)).

## P8 — Deploy + push alerts
Push alerts (starter ruled OUT, close matchup late, big swing; needs a real HTTPS address). Hosting platform, managed or self-run Postgres and Redis, `deploy.yml` (migrate, then roll out), domain and HTTPS, Google OAuth and Resend production setup, backups, live URL and screenshots in the README. Also Sign in and Onboarding (with U-37), moved from P6: done before anyone other than the owner uses the app. Plan: [Later Phases Outline § P8](../Build-Plan/P2-P8-Outline.md#p8--deploy--push-alerts).

## Later / optional
paid tier (Stripe) ([ADR-011](../Decisions/ADR-011-Monetization.md)) · AWS + Terraform migration ([ADR-022](../Decisions/ADR-022-Hosting-Container-Platform.md)).

## Status
2026-12-28: P1-P4 built and merged into `main`; P6 closed, everything built in it merged. P5 next: the floating glass tab bar merged (PR #17) and playoff odds built. P7 and P8 not started. Nothing is deployed yet.

Related: [Product Vision](Product-Vision.md) · [P1 Build Plan](../Build-Plan/P1-Build-Plan.md) · [Later Phases Outline](../Build-Plan/P2-P8-Outline.md)
