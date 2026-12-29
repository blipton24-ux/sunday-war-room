# No Huddle

A public, installable web app (PWA) that connects to your fantasy football leagues and tells you
what to do this week: who to start, who to pick up, whether you are winning right now, and how the
whole league ranks. It reads your Sleeper and ESPN leagues (private ones too), scores every player
with **its own machine-learning projection model** under your league's exact rules, and never
makes a move on your behalf. (Formerly Sunday War Room; the repository keeps that name until launch.)

> **Status (2026-12-21):** phases 1-4 are built, merged and pass CI on every push, and the app runs
> locally with one command. It is **not deployed yet** (P8).
> - **P1-P3:** Sleeper and ESPN sign-in and sync, lineup optimizer, matchup with live scores, waivers
>   ranked by points added to your lineup, a trade analyzer, and encrypted ESPN credentials.
> - **P4:** the projection model. XGBoost predicts each player's stats and your league's scoring turns
>   them into points. On four seasons it had never seen it misses by 5.47 points on average, against
>   5.98 for a plain season average and 5.48 for Sleeper's own projections
>   ([results](docs/Build-Plan/ML-Evaluation-Report.md)).
> - **P6, in progress:** a phone-first redesign, screen by screen. Done: the brand and shell, Home,
>   Lineup, Matchup, Waivers, Rankings and the player sheet. Next: Accuracy, then Trades, Settings
>   and sign-in ([build plan](docs/Build-Plan/P6-Build-Plan.md)).
> - **Later:** the AI assistant (P5), Yahoo (P7), deployment and push alerts (P8).
>
> Every decision and spec lives in the [docs vault](docs/README.md).

| Home | Lineup |
|---|---|
| ![Home: three gauges, the swaps to make, a waiver add and a trade idea](docs/screenshots/home-desktop.png) | ![Lineup: the call first, then the roster, with the player sheet beside it](docs/screenshots/lineup-desktop.png) |
| **Matchup** | **Rankings** |
| ![Matchup: the live box score, starters head to head, every other game in the league](docs/screenshots/matchup-desktop.png) | ![Rankings: every player in tiers, with an owner filter and search](docs/screenshots/rankings-desktop.png) |

*Screenshots are from demo data (a recorded Sleeper league and an invented NFL week), not a real person's league. Phone versions are in [docs/screenshots](docs/screenshots/).*

## Run it
Needs only [Docker](https://docs.docker.com/get-docker/). From this folder:
```bash
docker compose up --build
```
Open **http://localhost:3000**. With no email service configured, **"Email me a link" prints the
sign-in link in the web container's log** (`docker compose logs web`); then connect your Sleeper
username. The first start also loads NFL history in the background (about 10 seconds); the projection model trains from it in the worker.
Settings and real credentials (Google, Resend): [.env.example](.env.example).
The app and its data services are published on this machine only (`127.0.0.1`).

Developing the code natively instead: [api/README.md](api/README.md) and [web/README.md](web/README.md).

## Stack at a glance

| Layer | Choice |
|---|---|
| Frontend | Next.js + React + TypeScript, Tailwind CSS, PWA; design tokens in [DESIGN.md](DESIGN.md) |
| Backend | Python FastAPI (API server + background worker) |
| API | REST + OpenAPI, generated TypeScript client |
| Data | PostgreSQL (+ pgvector), Redis job queue (ARQ), nflverse NFL data |
| Projection model | pandas; XGBoost (gradient-boosted trees) predicting each stat, then your league's scoring; retrained weekly behind a sanity gate; walk-forward backtest with a paired bootstrap |
| Auth | Better Auth — Google sign-in + email magic links |
| AI | Claude tool-using agent + news retrieval (RAG), planned (P5) |
| Quality | pytest, Vitest, Playwright, axe accessibility checks, GitHub Actions CI (deploy comes with P8) |
| Integrations | Sleeper, ESPN (incl. private leagues, Fernet-encrypted cookies), Yahoo OAuth (P7, planned) |
| Ops | Docker + Compose; a container platform in P8 |

Every choice has a written decision record explaining the options and
trade-offs: see [docs/Decisions](docs/Decisions/INDEX.md).

## License

Copyright © 2026. **All rights reserved.** The source is public to read; it
may not be copied, modified or redistributed without permission. See
[ADR-028](docs/Decisions/ADR-028-Repo-Name-and-License.md).
