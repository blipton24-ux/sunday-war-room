---
title: "Decisions (ADR index)"
date: 2026-11-08
tags: [index, adr]
---
# Decisions — Architecture Decision Records

One record per decision: context, options considered, the choice, why, and trade-offs. All decided by the owner on 2026-11-08.

## Product & process
- [ADR-001 Vault location](ADR-001-Vault-Location.md): why the docs live in `FFCC/docs`
- [ADR-002 Fresh build](ADR-002-Fresh-Build.md): new code; old projects are lessons only
- [ADR-003 Documentation standard](ADR-003-Documentation-Standard.md): how decisions and concepts are written up
- [ADR-004 Production-grade bar](ADR-004-Production-Grade-Bar.md): the engineering bar behind every other choice
- [ADR-005 Public, multi-tenant](ADR-005-Public-Multi-Tenant.md): anyone can sign up
- [ADR-006 Platform adapters](ADR-006-Platform-Adapters.md): Sleeper, ESPN, Yahoo behind one interface
- [ADR-007 Feature set](ADR-007-Feature-Set.md): the four feature areas
- [ADR-008 Own projection model](ADR-008-Own-Projection-Model.md): nflverse-based model
- [ADR-009 Phasing](ADR-009-Phasing.md): P1–P4 (current order: ADR-049)
- [ADR-010 PWA](ADR-010-PWA.md): responsive web app, installable
- [ADR-011 Monetization](ADR-011-Monetization.md): free v1, payment-ready

## Technology
- [ADR-012 Frontend: Next.js](ADR-012-Frontend-NextJS.md): React + TypeScript + Tailwind
- [ADR-013 Backend: FastAPI](ADR-013-Backend-FastAPI.md): one Python codebase, API + worker
- [ADR-014 API: REST + OpenAPI](ADR-014-API-REST-OpenAPI.md): generated TS client
- [ADR-015 Database: PostgreSQL](ADR-015-Database-PostgreSQL.md): SQLAlchemy + Alembic
- [ADR-016 Ingestion: job queue](ADR-016-Ingestion-Job-Queue.md): Redis + ARQ
- [ADR-017 Auth: Auth.js](ADR-017-Auth-AuthJS.md): Google + magic links (library superseded by ADR-035)
- [ADR-018 AI: agent + RAG](ADR-018-AI-Agent-With-RAG.md): Claude, tools, pgvector news search
- [ADR-019 Testing](ADR-019-Testing.md): unit + integration + E2E
- [ADR-020 Docker + Compose](ADR-020-Docker-Compose.md): five containers
- [ADR-021 GitHub CI/CD](ADR-021-GitHub-CICD.md): public repo, Actions
- [ADR-022 Hosting](ADR-022-Hosting-Container-Platform.md): one container platform

## Design & execution
- [ADR-023 Broadcast style](ADR-023-Visual-Broadcast-Style.md): superseded by ADR-032
- [ADR-024 Dark-first theme](ADR-024-Theme-Dark-First.md): with light toggle
- [ADR-025 Bottom tabs](ADR-025-Navigation-Bottom-Tabs.md): Home · Lineup · Matchup · Chat · More
- [ADR-026 Execution order](ADR-026-Execution-Order.md): vault → review → P1
- [ADR-027 Public/private docs](ADR-027-Public-Private-Docs.md): engineering docs public, personal notes git-ignored
- [ADR-028 Repo name and license](ADR-028-Repo-Name-and-License.md): `fantasy-football-command-center`, all rights reserved
- [ADR-029 Email via Resend](ADR-029-Email-Resend.md): magic-link delivery
- [ADR-030 Stats in PostgreSQL](ADR-030-Stats-In-PostgreSQL.md): bulk-loaded nflverse history
- [ADR-031 Approved reuses](ADR-031-Approved-Reuses.md): what's adapted from the earlier projects, and when
- [ADR-032 Sunday War Room style](ADR-032-Visual-Sunday-War-Room-Style.md): flat Odyssey palette, player photos (replaces ADR-023)
- [ADR-033 Name: Sunday War Room](ADR-033-Name-Sunday-War-Room.md): app name, logo, repo `sunday-war-room`
- [ADR-034 Ship model v1, upgrade later](ADR-034-Ship-Model-v1-Upgrade-Later.md): P1 launches on model 1.0.0; upgrades after deploy, each gated on the backtest
- [ADR-035 Better Auth](ADR-035-Auth-Better-Auth.md): sign-in library (supersedes ADR-017's library choice)
- [ADR-036 API access through the web server](ADR-036-API-Access-Through-Web-Server.md): the browser never holds the API token
- [ADR-037 Headshots via the Next.js image cache](ADR-037-Headshots-Next-Image-Cache.md): resized, cached ESPN images with initials fallback (closes open question #13)
- [ADR-042 Deploy becomes Phase 5](ADR-042-Deploy-As-Phase-5.md): build P1–P4 locally with CI; deploy once the app is complete (amends ADR-009; hosting choice waits)
- [ADR-043 Phases renumbered](ADR-043-Phases-Renumbered.md): P5 improved model, P6 deploy + push alerts (phase table superseded by ADR-049, amended by ADR-050)
- [ADR-044 Live data sources](ADR-044-Live-Data-Sources.md): Sleeper points + ESPN public scoreboard for game state (closes open question #8)
- [ADR-045 Live delivery by polling](ADR-045-Live-Delivery-Polling.md): re-fetch every 30-60 s only while games are live (closes #7)
- [ADR-046 Any league](ADR-046-Any-League-Settings.md): every feature reads the league's waiver, roster and scoring settings
- [ADR-047 Waivers](ADR-047-Waivers-Value-Added.md): value added to my lineup, rest of season or this week, drop and FAAB bid suggestions
- [ADR-048 Trades](ADR-048-Trades-Lineup-Impact.md): lineup impact, any two teams, "best for me, still acceptable" suggestions
- [ADR-049 Phases reordered, ESPN first](ADR-049-Phases-Reordered-ESPN-First.md): P3 ESPN + Yahoo, P4 improved model, P5 AI assistant + strategy tendencies, P6 UI/UX overhaul, P7 deploy + push alerts (amended by ADR-050)
- [ADR-050 Yahoo is P7, deploy is P8](ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md): P3 ESPN only; Yahoo right before deployment
- [ADR-051 ESPN access](ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md): league link first, guided cookie paste for private leagues, own cookies only (closes open question #12)
- [ADR-052 Credential encryption](ADR-052-Credential-Encryption.md): app-level Fernet key from the environment; cookies never in job args, logs or responses
- [ADR-053 ESPN client](ADR-053-ESPN-Client-Own-Code.md): our own client; approved rewrites of earlier ESPN lessons (amends ADR-031)
- [ADR-060 P4 machine-learning model](ADR-060-P4-Machine-Learning-Stats-Then-Score.md): predict each stat with XGBoost, then score with the league's rules; the first P4 approach (ADR-054..059) removed, its measuring tools kept
- [ADR-061 How the ML model is tested and shipped](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md): season-by-season walk-forward on 2022-2025, settings chosen inside training seasons, ship rule, rank accuracy and outside benchmark reported
- [ADR-062 Training history from 2016](ADR-062-P4-Training-History-From-2016.md): the ML model loads and trains on every season from 2016
- [ADR-063 Depth charts and player background tables](ADR-063-P4-Depth-Charts-And-Player-Background-Tables.md): two new tables, filled from nflverse, for the ML model and the live compute
- [ADR-064 Spread-aware scoring of predicted stats](ADR-064-P4-Spread-Aware-Scoring-Of-Predicted-Stats.md): step and bonus rules score their expected value under a learned spread (gamma)
- [ADR-065 Retrain every 4 weeks in testing](ADR-065-P4-Retrain-Every-Four-Weeks-In-Testing.md): the four-season test retrains before weeks 1, 5, 9 and 13 with the season so far added
- [ADR-066 Sleeper's projections as a local benchmark](ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md): fetched into a git-ignored cache, totals in reports only, never a model input
- [ADR-067 P4 scope: the best model now](ADR-067-P4-Scope-For-The-Best-Model-Now.md): every model experiment with evidence goes into P4, rest-of-season model added, second-half injuries marked
- [ADR-068 Questionable players projected as if they play](ADR-068-P4-Questionable-Players-Projected-If-Playing.md): trimmed "if he plays" number shown, fitted chance he plays beside it and in win probability
- [ADR-069 Practice status in the model, news shown only](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md): the chance he plays uses the official practice report; ESPN's injury news is displayed, never a model input
- [ADR-070 Tuning run](ADR-070-P4-Tuning-Run-Grid-Targets-History.md): settings grid widened to 24, the model kept for every target, training from 2012 tested and kept only if better
- [ADR-071 Play-by-play counts only](ADR-071-P4-Play-By-Play-Counts-Only.md): play-by-play becomes per-player-week counts (goal-line, red-zone, end-zone); the plays are not stored
- [ADR-072 One model, no blend](ADR-072-P4-One-Model-No-Blend.md): 2.0.0 projects QB, RB, WR and TE with the ML model alone; 1.0.0's method retires for them
- [ADR-073 Model trainings in the database](ADR-073-P4-Model-Trainings-In-The-Database.md): every training stored in `model_trainings`; `model_version` names the method, each projection records its training
- [ADR-074 Late injuries](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md): ESPN's injury feed polled near each kickoff, and Sunday's Sleeper fetch moved after inactives
- [ADR-075 Questionable starters](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md): start/sit advice says start him if active and names a fallback; chance-weighted only when the fallback locks first
- [ADR-076 Weekly retrain with a sanity gate](ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md): a Tuesday training goes live only if complete, not worse on its held-back season, and without sudden position shifts
- [ADR-077 Rest-of-season points over replacement](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md): value shown over the last starter league-wide; the long-range model built only if 2.0.0 carried across still loses
- [ADR-078 Step 7 trimmed](ADR-078-P4-Trim-Step-7-Scoring-Rules-To-Step-12.md): 7e is one test (changed-teams flag); the play-by-play scoring rules move to step 12, where the owner's league needs them (defense)
- [ADR-079 Ranges per scoring family](ADR-079-P4-Ranges-Per-Scoring-Family.md): ranges refit on the ML model's misses per position and scoring family, checked on a held-out season, refit once a season
- [ADR-080 Explanations from his usual, after going live](ADR-080-P4-Explanations-From-His-Usual-After-Going-Live.md): factors explain the change from his usual projection; step 10 is built before step 9
- [ADR-081 Going live in shadow mode](ADR-081-P4-Going-Live-In-Shadow-Mode.md): 2.0.0 computed and graded beside 1.0.0 until the ship decision; owner preview; minimal screen changes
- [ADR-082 Start/sit with chance and lock timing](ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md): under 50% benched with a note, may-not-play and late players in FLEX, and the jam check decides now when no fallback will be open
- [ADR-083 Player news for every player, archived](ADR-083-P4-Player-News-For-Every-Player-Archived.md): this week's Rotowire note for every player, the injury note for long injuries, every note archived, shown only
- [ADR-084 Explanations as directions with facts](ADR-084-P4-Explanations-As-Directions-With-Facts.md): the total against his usual in points, then each reason as an arrow with one real fact; a fair split decides the arrows, never shown
- [ADR-085 Missing lines estimated from team scoring](ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md): a game with no posted line gets one from the teams' points scored and allowed and home field; no retrain
- [ADR-086 Stale job runs expire on read](ADR-086-Stale-Job-Runs-Expire-On-Read.md): a queued/running run older than its retries' time limits plus 10 minutes is marked failed when read, finish time left empty
- [ADR-087 Ship 2.0.0 by backtest](ADR-087-P4-Ship-By-Backtest.md): the 2026 look is a walk-forward backtest; weeks the app missed are filled by backtest, labelled on the Accuracy page, never on a matchup screen
- [ADR-088 Kickers and defenses, model 2.1.0](ADR-088-P4-Kickers-And-Defenses-2-1-0.md): K and DEF get their own XGBoost models (defense counts from play-by-play), pass the ship rule in every format, and ship with every position as 2.1.0
- [ADR-089 Return dates only extend](ADR-089-P4-Return-Dates-Only-Extend.md): ESPN's expected return date makes a rest-of-season absence longer than the status rule, never shorter
- [ADR-090 Rankings screen](ADR-090-P4-Rankings-Screen.md): every player ranked, rest of season by value over the last starter, this week by projection; position filters and owner tags
- [ADR-091 Rankings value on an S-curve](ADR-091-P4-Rankings-Value-On-An-S-Curve.md): the 0-100 value on an S-curve whose middle sits a quarter of the best edge above the last starter (replaces ADR-090's log curve)
- [ADR-092 Ranges per projection band](ADR-092-P4-Ranges-Per-Projection-Band.md): range spreads fitted per projected-points band for QB/RB/WR/TE, so an 80% range holds about 80% at every size (M-39)
- [ADR-093 Defense scoring from play-by-play](ADR-093-P4-Defense-Scoring-From-Play-By-Play.md): defense touchdowns by kind and ESPN's points allowed counted from play-by-play; 290 of 293 games match ESPN (M-40)
- [ADR-094 One loop and note templates](ADR-094-One-Loop-Process-And-Note-Templates.md): every piece of work goes Shape → Decide → Design → Build → Review → Test → Ship → Learn, one tool per step; every note starts from a template
- [ADR-095 P6 UI before P5](ADR-095-P6-UI-Before-P5.md): the UI/UX overhaul runs next, phone-first, then the AI assistant; phase numbers unchanged
- [ADR-096 Slim phone header](ADR-096-P6-Slim-Phone-Header.md): Slim header
- [ADR-097 Chat tab hidden until P5](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md): Chat is hidden in P6: the bottom bar is Home · Lineup · Matchup · More
- [ADR-098 One player sheet for every player tap](ADR-098-P6-Player-Sheet.md): Tapping any player anywhere opens one player sheet over the current screen (range, reasons, news, points over the last starter), pulled up to full height and swiped down to return
- [ADR-099 Five shared screen states](ADR-099-P6-Shared-Screen-States.md): Every screen uses five shared patterns: loading, grey shapes laid out like the content (no spinners); empty, one sentence on why and one action; error, what failed and Retry, keeping the last data on screen; stale or syncing, a quiet "as of 10:42" line; partial, each section loads on its own
- [ADR-100 Offline: keep data while the app is open](ADR-100-P6-Offline-Keeps-Data-While-Open.md): While the app is open, losing signal keeps the last numbers on screen with the "as of" line ([ADR-099](ADR-099-P6-Shared-Screen-States.md))
- [ADR-101 Theme follows the phone's setting](ADR-101-P6-Theme-Follows-The-Phone.md): The app follows the phone's light or dark setting, with an override (light, dark, match phone) in Settings
- [ADR-102 Cards only for things you act on](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md): A card is used only for something you act on or that stands alone (the matchup scoreboard, a suggested swap, a trade idea)
- [ADR-103 DESIGN.md holds the design tokens](ADR-103-P6-DESIGN-md-Holds-The-Tokens.md): `FFCC/DESIGN.md` holds the exact values (colors, fonts, spacing, radii); the [Design System spec](../Specs/Design-System.md) holds the reasons and links to it
- [ADR-104 Desktop: a sidebar and two columns](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md): On desktop the app uses a left sidebar for navigation and two columns where they help; the player sheet opens as a right-hand panel
- [ADR-105 Five accessibility basics in the design system](ADR-105-P6-Accessibility-Basics.md): The design system adds: visible focus rings in the palette; live scores announced politely to screen readers; animation off under the phone's reduce-motion setting; layouts that work at 200% text zoom; nothing shown by color alone
- [ADR-106 The app is named No Huddle](ADR-106-P6-Name-No-Huddle.md): product name No Huddle; the repo is renamed at launch after the name checks
- [ADR-107 The brand color is Volt](ADR-107-P6-Brand-Color-Volt.md): Volt `#C8F031` is the brand color, used sparingly with dark text
- [ADR-108 Laminate and graphite neutrals](ADR-108-P6-Laminate-And-Graphite-Neutrals.md): laminate light and graphite dark neutrals; START, SIT, CLOSE colors always with their word
- [ADR-109 Fonts: Schibsted Grotesk and Source Sans 3](ADR-109-P6-Fonts-Schibsted-Grotesk-And-Source-Sans-3.md): Schibsted Grotesk for display, Source Sans 3 with tabular numbers for text
- [ADR-110 Shapes, spacing and motion](ADR-110-P6-Shapes-Spacing-And-Motion.md): small corners, compact spacing, minimal motion with one authored moment
- [ADR-111 The logo is leaning arrowheads on a Volt tile](ADR-111-P6-Logo-Leaning-Arrowheads.md): two heavy arrowheads leaning 14°, ink on Volt; SVG masters in `design/logo/`
- [ADR-112 App shell: a slim score strip on every screen](ADR-112-P6-App-Shell-Score-Strip.md): score, LIVE/PROJ and win chance on top; league and week under the page title; amends ADR-096
- [ADR-113 NFL teams shown as color chips](ADR-113-P6-Team-Color-Chips.md): team code on a chip in its main color; no logos, no fantasy pictures
- [ADR-114 "What this number means" sheet: short and plain](ADR-114-P6-Number-Sheet-Short-And-Plain.md): labelled lines for projection, range, why, frozen at kickoff
- [ADR-115 Shared parts and screen states](ADR-115-P6-Shared-Parts-And-States.md): buttons, inputs, loading, empty, error, stale, offline, unscored rules, league switcher
- [ADR-116 Big scores use proportional figures](ADR-116-P6-Big-Scores-Proportional-Figures.md): the big scoreboard number reads "106.3"; every other number stays tabular
- [ADR-117 Settings lives in the league menu on desktop](ADR-117-P6-Settings-In-League-Menu.md): the sidebar list holds the football screens; Settings sits with refresh and sign out
- [ADR-118 Home answers "do I need to do anything?"](ADR-118-P6-Home-Is-An-Attention-List.md): a ranked to-do list; the score card and accuracy card leave Home
- [ADR-119 What Home shows](ADR-119-P6-Home-Contents.md): lineup fixes, injuries, waiver tip, trade idea, news, locks soon; every league; last week's recap
- [ADR-120 Three rings at the top of Home](ADR-120-P6-Home-Rings.md): Lineup, Strength, Playoffs (the playoff simulation is its own step)
- [ADR-121 Home design: gauges, ordered list, no week switcher](ADR-121-P6-Home-Design.md): gauges with plain labels, one swap card, order by day and urgency, two-column desktop
- [ADR-122 How Home is built](ADR-122-P6-Home-Build-Choices.md): one `/home` endpoint, best call in the recap, strength from best lineup rest of season, trade idea at +1 pt/wk
- [ADR-123 Lineup leads with the call](ADR-123-P6-Lineup-Leads-With-The-Call.md): the call, advice, Starters, Bench; no score card or posters; "You're set"; finished-week line; unscored line
- [ADR-124 Lineup opens the platform and checks back](ADR-124-P6-Lineup-Open-The-Platform-And-Check-Back.md): Open Sleeper / ESPN on the call card, a refresh on return
- [ADR-125 Lineup rows: live points, tags only on rows that change](ADR-125-P6-Lineup-Rows-Live-Points-And-Tags.md): points so far, clock and lock once a game starts (U-04)
- [ADR-126 Swaps under half a point are not shown](ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md): 0.5-point cutoff on Lineup and Home (U-18)
- [ADR-127 The player sheet is built with Lineup](ADR-127-P6-Player-Sheet-Built-With-Lineup.md): built in step 3; desktop opens on the call's player
- [ADR-128 Lineup design: call lines with slot tags](ADR-128-P6-Lineup-Design.md): V1 lines, a slot tag on each, moves inside the call under their swap
- [ADR-038 Service worker scope](ADR-038-Service-Worker-Scope.md): static files and an offline page only, never API data (offline data is backlog U-11)
- [ADR-039 Python dependency lock (uv)](ADR-039-Python-Dependency-Lock-uv.md): exact, repeatable installs for Windows and Linux
- [ADR-040 End-to-end test approach](ADR-040-End-to-End-Test-Approach.md): real browser, whole container stack, recorded league plus seeded NFL data, real magic-link sign-in
- [ADR-041 Accessibility standard](ADR-041-Accessibility-Standard.md): WCAG 2.1 AA enforced by axe on every screen; palette adjustments

Up: [Home](../README.md)
