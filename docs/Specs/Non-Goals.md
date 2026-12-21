---
title: "Non-Goals"
date: 2026-11-08
tags: [spec, product]
---
# Non-Goals

## Purpose
Things No Huddle deliberately does **not** do. Each keeps scope, risk or legal exposure down.

## The list
- **No writes to any platform.** No lineup changes, waiver claims, trades or messages sent to Sleeper/ESPN/Yahoo. No Huddle recommends; the user acts in their platform's app, and the app opens it for them ([ADR-124](../Decisions/ADR-124-P6-Lineup-Open-The-Platform-And-Check-Back.md)). Making the swap from inside the app is only an idea so far (backlog P-31) and would need its own decision.
- **No betting or daily fantasy (DFS) features.** Season-long leagues only.
- **No native app-store apps** in v1 ([ADR-010](../Decisions/ADR-010-PWA.md)). P6 is phone-first so a store app later needs no redesign ([ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md)).
- **No payments** in v1 ([ADR-011](../Decisions/ADR-011-Monetization.md)).
- **No passwords stored**: Google and magic links only ([ADR-035](../Decisions/ADR-035-Auth-Better-Auth.md)).
- **No scraping behind logins** other than the user-authorized ESPN cookie flow in P3.
- **The AI never takes actions**: read-only tools only ([ADR-018](../Decisions/ADR-018-AI-Agent-With-RAG.md)).
- **No black-box numbers**: anything shown must be explainable from its reasons ([ADR-084](../Decisions/ADR-084-P4-Explanations-As-Directions-With-Facts.md)).
- **No other company's projections in the app.** Sleeper's are a local benchmark only ([ADR-066](../Decisions/ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md)).
- **No copying another app's look or branding**: an original design ([Design System](Design-System.md)).

Related: [Product Vision](Product-Vision.md) · [Features by Phase](Features-by-Phase.md)
