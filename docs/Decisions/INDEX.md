---
title: "Decisions (ADR index)"
date: 2026-11-08
tags: [index, adr]
---
# Decisions: Architecture Decision Records

One record per decision: the context, the options, the choice, why, and the trade-offs. The owner makes every one ([ADR-003](ADR-003-Documentation-Standard.md)). There are 148, from ADR-001 (2026-11-08) to ADR-159 (2026-12-21).

- **Records are history.** They are not rewritten when things change; a newer record replaces them, and a line at the top of the old one says so.
- **Two gaps in the numbers:** ADR-054 to ADR-059 were the first P4 approach, removed when P4 restarted ([ADR-060](ADR-060-P4-Machine-Learning-Stats-Then-Score.md)); ADR-135 to ADR-139 were never used.
- **Old names:** records before ADR-106 call the app Sunday War Room.

## Product and scope
- [ADR-002 Fresh build](ADR-002-Fresh-Build.md): new code; old projects are lessons only
- [ADR-004 Production-grade bar](ADR-004-Production-Grade-Bar.md): the engineering bar behind every other choice
- [ADR-005 Public, multi-tenant](ADR-005-Public-Multi-Tenant.md): anyone can sign up
- [ADR-006 Platform adapters](ADR-006-Platform-Adapters.md): Sleeper, ESPN, Yahoo behind one interface
- [ADR-007 Feature set](ADR-007-Feature-Set.md): the four feature areas
- [ADR-008 Own projection model](ADR-008-Own-Projection-Model.md): our own model from nflverse data
- [ADR-010 PWA](ADR-010-PWA.md): responsive web app, installable
- [ADR-011 Monetization](ADR-011-Monetization.md): free v1, payment-ready
- [ADR-106 The app is named No Huddle](ADR-106-P6-Name-No-Huddle.md): product name No Huddle; the repo is renamed at launch after the name checks

## How we work
- [ADR-001 Vault location](ADR-001-Vault-Location.md): why the docs live in `FFCC/docs`
- [ADR-003 Documentation standard](ADR-003-Documentation-Standard.md): how decisions and concepts are written up
- [ADR-026 Execution order](ADR-026-Execution-Order.md): vault → review → P1
- [ADR-027 Public/private docs](ADR-027-Public-Private-Docs.md): engineering docs public, personal notes git-ignored
- [ADR-028 Repo name and license](ADR-028-Repo-Name-and-License.md): all rights reserved; the repo name part is **superseded by ADR-033**
- [ADR-094 One loop and note templates](ADR-094-One-Loop-Process-And-Note-Templates.md): every piece of work goes Shape → Decide → Design → Build → Review → Test → Ship → Learn, one tool per step; every note starts from a template

## Phase order
Latest first to read: ADR-168 gives the order in force (with ADR-050).

- [ADR-009 Phasing](ADR-009-Phasing.md): P1-P4 (current order: ADR-049, ADR-050, ADR-095)
- [ADR-034 Ship model v1, upgrade later](ADR-034-Ship-Model-v1-Upgrade-Later.md): P1 launched on model 1.0.0; upgrades came in P4, each gated on the backtest
- [ADR-042 Deploy becomes Phase 5](ADR-042-Deploy-As-Phase-5.md): build locally with CI, deploy once the app is complete (now P8, ADR-050)
- [ADR-043 Phases renumbered](ADR-043-Phases-Renumbered.md): **superseded by ADR-049**
- [ADR-049 Phases reordered, ESPN first](ADR-049-Phases-Reordered-ESPN-First.md): P3 ESPN, P4 model, P5 AI, P6 UI; amended by ADR-050, ADR-095 and ADR-168
- [ADR-050 Yahoo is P7, deploy is P8](ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md): P3 is ESPN only; Yahoo right before deployment
- [ADR-095 P6 UI before P5](ADR-095-P6-UI-Before-P5.md): the UI/UX overhaul runs next, phone-first, then the AI assistant; phase numbers unchanged
- [ADR-168 P6 closed, P5 is Strategy](ADR-168-P5-Strategy-Phase-And-P6-Closed.md): sign-in and onboarding move to P8; seven parts, chat last

## Technology
- [ADR-012 Frontend: Next.js](ADR-012-Frontend-NextJS.md): React + TypeScript + Tailwind
- [ADR-013 Backend: FastAPI](ADR-013-Backend-FastAPI.md): one Python codebase, API + worker
- [ADR-014 API: REST + OpenAPI](ADR-014-API-REST-OpenAPI.md): generated TS client
- [ADR-015 Database: PostgreSQL](ADR-015-Database-PostgreSQL.md): SQLAlchemy + Alembic
- [ADR-016 Ingestion: job queue](ADR-016-Ingestion-Job-Queue.md): Redis + ARQ
- [ADR-017 Auth: Auth.js](ADR-017-Auth-AuthJS.md): **superseded by ADR-035** (library only); Google + magic links stand
- [ADR-018 AI: agent + RAG](ADR-018-AI-Agent-With-RAG.md): Claude, tools, pgvector news search
- [ADR-019 Testing](ADR-019-Testing.md): unit + integration + E2E
- [ADR-020 Docker + Compose](ADR-020-Docker-Compose.md): five containers
- [ADR-021 GitHub CI/CD](ADR-021-GitHub-CICD.md): public repo, Actions
- [ADR-022 Hosting](ADR-022-Hosting-Container-Platform.md): one container platform
- [ADR-029 Email via Resend](ADR-029-Email-Resend.md): magic-link delivery
- [ADR-030 Stats in PostgreSQL](ADR-030-Stats-In-PostgreSQL.md): bulk-loaded nflverse history
- [ADR-035 Better Auth](ADR-035-Auth-Better-Auth.md): sign-in library (supersedes ADR-017's library choice)
- [ADR-036 API access through the web server](ADR-036-API-Access-Through-Web-Server.md): the browser never holds the API token
- [ADR-037 Headshots via the Next.js image cache](ADR-037-Headshots-Next-Image-Cache.md): resized, cached ESPN images with initials fallback (closes open question #13)
- [ADR-038 Service worker scope](ADR-038-Service-Worker-Scope.md): static files and an offline page only, never API data (offline data is backlog U-11)
- [ADR-039 Python dependency lock (uv)](ADR-039-Python-Dependency-Lock-uv.md): exact, repeatable installs for Windows and Linux
- [ADR-040 End-to-end test approach](ADR-040-End-to-End-Test-Approach.md): real browser, whole container stack, recorded league plus seeded NFL data, real magic-link sign-in
- [ADR-041 Accessibility standard](ADR-041-Accessibility-Standard.md): WCAG 2.1 AA enforced by axe on every screen; palette adjustments
- [ADR-086 Stale job runs expire on read](ADR-086-Stale-Job-Runs-Expire-On-Read.md): a queued/running run older than its retries' time limits plus 10 minutes is marked failed when read, finish time left empty

## Any league, live game day, waivers, trades (P2)
- [ADR-044 Live data sources](ADR-044-Live-Data-Sources.md): Sleeper points + ESPN public scoreboard for game state (closes open question #8)
- [ADR-045 Live delivery by polling](ADR-045-Live-Delivery-Polling.md): re-fetch every 30-60 s only while games are live (closes #7)
- [ADR-046 Any league](ADR-046-Any-League-Settings.md): every feature reads the league's waiver, roster and scoring settings
- [ADR-047 Waivers](ADR-047-Waivers-Value-Added.md): value added to my lineup, rest of season or this week, drop and FAAB bid suggestions
- [ADR-048 Trades](ADR-048-Trades-Lineup-Impact.md): lineup impact, any two teams, "best for me, still acceptable" suggestions

## ESPN (P3)
- [ADR-051 ESPN access](ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md): league link first, guided cookie paste for private leagues, own cookies only (closes open question #12)
- [ADR-052 Credential encryption](ADR-052-Credential-Encryption.md): app-level Fernet key from the environment; cookies never in job args, logs or responses
- [ADR-053 ESPN client](ADR-053-ESPN-Client-Own-Code.md): our own client; approved rewrites of earlier ESPN lessons (amends ADR-031)

## Projection model (P4): how it predicts
- [ADR-031 Approved reuses](ADR-031-Approved-Reuses.md): what's adapted from the earlier projects, and when
- [ADR-060 P4 machine-learning model](ADR-060-P4-Machine-Learning-Stats-Then-Score.md): predict each stat with XGBoost, then score with the league's rules; the first P4 approach (ADR-054..059) removed, its measuring tools kept
- [ADR-062 Training history from 2016](ADR-062-P4-Training-History-From-2016.md): the ML model loads and trains on every season from 2016
- [ADR-063 Depth charts and player background tables](ADR-063-P4-Depth-Charts-And-Player-Background-Tables.md): two new tables, filled from nflverse, for the ML model and the live compute
- [ADR-064 Spread-aware scoring of predicted stats](ADR-064-P4-Spread-Aware-Scoring-Of-Predicted-Stats.md): step and bonus rules score their expected value under a learned spread (gamma)
- [ADR-068 Questionable players projected as if they play](ADR-068-P4-Questionable-Players-Projected-If-Playing.md): trimmed "if he plays" number shown, fitted chance he plays beside it and in win probability
- [ADR-069 Practice status in the model, news shown only](ADR-069-P4-Practice-Status-In-The-Model-News-Shown-Only.md): the chance he plays uses the official practice report; ESPN's injury news is displayed, never a model input
- [ADR-070 Tuning run](ADR-070-P4-Tuning-Run-Grid-Targets-History.md): settings grid widened to 24, the model kept for every target, training from 2012 tested and kept only if better
- [ADR-071 Play-by-play counts only](ADR-071-P4-Play-By-Play-Counts-Only.md): play-by-play becomes per-player-week counts (goal-line, red-zone, end-zone); the plays are not stored
- [ADR-072 One model, no blend](ADR-072-P4-One-Model-No-Blend.md): 2.0.0 projects QB, RB, WR and TE with the ML model alone; 1.0.0's method retires for them
- [ADR-078 Step 7 trimmed](ADR-078-P4-Trim-Step-7-Scoring-Rules-To-Step-12.md): 7e is one test (changed-teams flag); the play-by-play scoring rules move to step 12, where the owner's league needs them (defense)
- [ADR-085 Missing lines estimated from team scoring](ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md): a game with no posted line gets one from the teams' points scored and allowed and home field; no retrain
- [ADR-088 Kickers and defenses, model 2.1.0](ADR-088-P4-Kickers-And-Defenses-2-1-0.md): K and DEF get their own XGBoost models (defense counts from play-by-play), pass the ship rule in every format, and ship with every position as 2.1.0
- [ADR-093 Defense scoring from play-by-play](ADR-093-P4-Defense-Scoring-From-Play-By-Play.md): defense touchdowns by kind and ESPN's points allowed counted from play-by-play; 290 of 293 games match ESPN (M-40)

## Projection model (P4): how it is tested, shipped and run
- [ADR-061 How the ML model is tested and shipped](ADR-061-P4-How-The-ML-Model-Is-Tested-And-Shipped.md): season-by-season walk-forward on 2022-2025, settings chosen inside training seasons, ship rule, rank accuracy and outside benchmark reported
- [ADR-065 Retrain every 4 weeks in testing](ADR-065-P4-Retrain-Every-Four-Weeks-In-Testing.md): the four-season test retrains before weeks 1, 5, 9 and 13 with the season so far added
- [ADR-066 Sleeper's projections as a local benchmark](ADR-066-P4-Sleeper-Projections-As-A-Local-Benchmark.md): fetched into a git-ignored cache, totals in reports only, never a model input
- [ADR-067 P4 scope: the best model now](ADR-067-P4-Scope-For-The-Best-Model-Now.md): every model experiment with evidence goes into P4, rest-of-season model added, second-half injuries marked
- [ADR-073 Model trainings in the database](ADR-073-P4-Model-Trainings-In-The-Database.md): every training stored in `model_trainings`; `model_version` names the method, each projection records its training
- [ADR-076 Weekly retrain with a sanity gate](ADR-076-P4-Weekly-Retrain-With-A-Sanity-Gate.md): a Tuesday training goes live only if complete, not worse on its held-back season, and without sudden position shifts
- [ADR-079 Ranges per scoring family](ADR-079-P4-Ranges-Per-Scoring-Family.md): ranges refit on the ML model's misses per position and scoring family, checked on a held-out season, refit once a season
- [ADR-081 Going live in shadow mode](ADR-081-P4-Going-Live-In-Shadow-Mode.md): 2.0.0 computed and graded beside 1.0.0 until the ship decision; owner preview; minimal screen changes
- [ADR-087 Ship 2.0.0 by backtest](ADR-087-P4-Ship-By-Backtest.md): the 2026 look is a walk-forward backtest; weeks the app missed are filled by backtest, labelled on the Accuracy page, never on a matchup screen
- [ADR-092 Ranges per projection band](ADR-092-P4-Ranges-Per-Projection-Band.md): range spreads fitted per projected-points band for QB/RB/WR/TE, so an 80% range holds about 80% at every size (M-39)

## Projection model (P4): what the user sees
- [ADR-074 Late injuries](ADR-074-P4-Late-Injuries-ESPN-Feed-And-Sunday-Sleeper-Fetch.md): ESPN's injury feed polled near each kickoff, and Sunday's Sleeper fetch moved after inactives
- [ADR-075 Questionable starters](ADR-075-P4-Questionable-Starters-Start-If-Active-With-Fallback.md): start/sit advice says start him if active and names a fallback; chance-weighted only when the fallback locks first
- [ADR-077 Rest-of-season points over replacement](ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md): value shown over the last starter league-wide; the long-range model built only if 2.0.0 carried across still loses
- [ADR-080 Explanations from his usual, after going live](ADR-080-P4-Explanations-From-His-Usual-After-Going-Live.md): factors explain the change from his usual projection; step 10 is built before step 9
- [ADR-082 Start/sit with chance and lock timing](ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md): under 50% benched with a note, may-not-play and late players in FLEX, and the jam check decides now when no fallback will be open
- [ADR-083 Player news for every player, archived](ADR-083-P4-Player-News-For-Every-Player-Archived.md): this week's Rotowire note for every player, the injury note for long injuries, every note archived, shown only
- [ADR-084 Explanations as directions with facts](ADR-084-P4-Explanations-As-Directions-With-Facts.md): the total against his usual in points, then each reason as an arrow with one real fact; a fair split decides the arrows, never shown
- [ADR-089 Return dates only extend](ADR-089-P4-Return-Dates-Only-Extend.md): ESPN's expected return date makes a rest-of-season absence longer than the status rule, never shorter
- [ADR-090 Rankings screen](ADR-090-P4-Rankings-Screen.md): every player ranked, rest of season by value over the last starter, this week by projection; the screen itself was redone in ADR-146 to ADR-152
- [ADR-091 Rankings value on an S-curve](ADR-091-P4-Rankings-Value-On-An-S-Curve.md): the 0-100 value on an S-curve whose middle sits a quarter of the best edge above the last starter (replaces ADR-090's log curve)

## Design system and shell (P6)
- [ADR-096 Slim phone header](ADR-096-P6-Slim-Phone-Header.md): no logo or buttons in the header; pull down to refresh; amended by ADR-112
- [ADR-097 Chat tab hidden until P5](ADR-097-P6-Chat-Tab-Hidden-Until-P5.md): Chat is hidden in P6: the bottom bar is Home · Lineup · Matchup · More
- [ADR-098 One player sheet for every player tap](ADR-098-P6-Player-Sheet.md): tapping any player opens one sheet over the current screen; what is on it: ADR-150
- [ADR-099 Five shared screen states](ADR-099-P6-Shared-Screen-States.md): loading, empty, error, stale and partial look the same everywhere
- [ADR-100 Offline: keep data while the app is open](ADR-100-P6-Offline-Keeps-Data-While-Open.md): the last numbers stay on screen with their time; nothing is stored on the phone
- [ADR-101 Theme follows the phone's setting](ADR-101-P6-Theme-Follows-The-Phone.md): light or dark follows the phone, with an override in Settings; supersedes ADR-024
- [ADR-102 Cards only for things you act on](ADR-102-P6-Cards-Only-For-Things-You-Act-On.md): lists are plain rows under headings
- [ADR-103 DESIGN.md holds the design tokens](ADR-103-P6-DESIGN-md-Holds-The-Tokens.md): exact values in `DESIGN.md`, reasons in the [Design System spec](../Specs/Design-System.md)
- [ADR-104 Desktop: a sidebar and two columns](ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md): a sidebar, two columns where they help, the player sheet on the right
- [ADR-105 Five accessibility basics in the design system](ADR-105-P6-Accessibility-Basics.md): focus rings, polite live scores, reduced motion, 200% text zoom, nothing by color alone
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
- [ADR-142 No middle dots between words](ADR-142-P6-No-Middle-Dots.md): sentences, commas or labelled columns; numbers not in pill tags
- [ADR-145 P6 polish after the first screens](ADR-145-P6-Polish-After-The-First-Screens.md): rank and value in the sheet, past weeks fill in, Volt finished scores, Waivers top 3 with Add on every row and This Week first, no league name under titles

## Home (P6)
- [ADR-118 Home answers "do I need to do anything?"](ADR-118-P6-Home-Is-An-Attention-List.md): a ranked to-do list; the score card and accuracy card leave Home
- [ADR-119 What Home shows](ADR-119-P6-Home-Contents.md): lineup fixes, injuries, waiver tip, trade idea, news, locks soon; every league; last week's recap
- [ADR-120 Three rings at the top of Home](ADR-120-P6-Home-Rings.md): Lineup, Strength, Playoffs (the playoff simulation is its own step)
- [ADR-121 Home design: gauges, ordered list, no week switcher](ADR-121-P6-Home-Design.md): gauges with plain labels, one swap card, order by day and urgency, two-column desktop
- [ADR-122 How Home is built](ADR-122-P6-Home-Build-Choices.md): one `/home` endpoint, best call in the recap, strength from best lineup rest of season, trade idea at +1 pt/wk

## Lineup (P6)
- [ADR-123 Lineup leads with the call](ADR-123-P6-Lineup-Leads-With-The-Call.md): the call, advice, Starters, Bench; no score card or posters; "You're set"; finished-week line; unscored line
- [ADR-124 Lineup opens the platform and checks back](ADR-124-P6-Lineup-Open-The-Platform-And-Check-Back.md): Open Sleeper / ESPN on the call card, a refresh on return
- [ADR-125 Lineup rows: live points, tags only on rows that change](ADR-125-P6-Lineup-Rows-Live-Points-And-Tags.md): points so far, clock and lock once a game starts (U-04)
- [ADR-126 Swaps under half a point are not shown](ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md): 0.5-point cutoff on Lineup and Home (U-18)
- [ADR-128 Lineup design: call lines with slot tags](ADR-128-P6-Lineup-Design.md): V1 lines, a slot tag on each, moves inside the call under their swap
- [ADR-154 Empty spots and a live season square](ADR-154-P6-Empty-Spots-And-Live-Season-Square.md): Lineup and Matchup show empty starting spots; this week's square shows points once his game starts; no best-week ring

## Matchup (P6)
- [ADR-129 On Matchup the score strip grows into the scoreboard](ADR-129-P6-Matchup-Strip-Grows-Into-The-Scoreboard.md): grows on Matchup, shrinks and pins on scroll; Volt for you, grey for them; "Won by" when final (U-21)
- [ADR-130 Tapping the score strip opens Matchup](ADR-130-P6-Tapping-The-Strip-Opens-Matchup.md): from any screen; the logo still goes Home
- [ADR-131 Matchup rows: mirrored plain rows, folded benches](ADR-131-P6-Matchup-Mirrored-Rows-And-Benches.md): every player opens the sheet; "leader bold" **replaced by ADR-149**
- [ADR-132 Around the league](ADR-132-P6-Matchup-Around-The-League.md): the week's other matchups, tap to open; desktop right column (U-08)
- [ADR-133 Matchup live lines](ADR-133-P6-Matchup-Live-Lines.md): "Kelce needs 7.7 to win"; no players-left count or big days; clocks-down banner
- [ADR-134 Matchup design: the box score, rows right under it](ADR-134-P6-Matchup-Design.md): V2 box score, week switcher in the scoreboard; number styling replaced by ADR-149
- [ADR-149 Matchup numbers all bold](ADR-149-P6-Matchup-All-Numbers-Bold.md): every score and projection bold, no leader styling; replaces part of ADR-131 and ADR-134

## Waivers (P6)
- [ADR-140 Waivers leads with one call](ADR-140-P6-Waivers-Leads-With-One-Call.md): the best add as one card, then the lists; amended by ADR-145 (opens on This Week) and ADR-153
- [ADR-141 Waivers also shows bench upgrades](ADR-141-P6-Waivers-Bench-Upgrades.md): beat the weakest bench player by 1+ pt/wk, keep a backup RB and WR; lineup adds need 0.5+ pt/wk
- [ADR-143 Waivers design](ADR-143-P6-Waivers-Design.md): Volt call card with number columns and an Add on Sleeper / Claim on ESPN button, Scores and Adds columns, player sheet on the desktop right
- [ADR-144 How Waivers is built](ADR-144-P6-Waivers-Build-Choices.md): one endpoint with lineup and bench rows, player-against-player bench value, button to the free-agent page
- [ADR-153 Best add can be a bench upgrade](ADR-153-P6-Best-Add-Falls-Back-To-Bench.md): Waivers' lead card falls back to the best bench upgrade; Matchup fits a laptop screen; panel card lines up

## Rankings (P6)
- [ADR-146 Rankings is a reference list](ADR-146-P6-Rankings-Is-A-Reference-List.md): no call card, opens on rest of season
- [ADR-147 Rankings owner filter](ADR-147-P6-Rankings-Owner-Filter.md): All, My team, Free agents, with league-wide ranks kept
- [ADR-148 Rankings search](ADR-148-P6-Rankings-Search.md): a name search box over the whole list, each row keeping its real rank
- [ADR-151 Rankings design](ADR-151-P6-Rankings-Design.md): pinned controls, tier headers that pin, Volt edge on your players; tier rule **replaced by ADR-152**

## Player sheet (P6)
- [ADR-127 The player sheet is built with Lineup](ADR-127-P6-Player-Sheet-Built-With-Lineup.md): built in step 3; desktop opens on the call's player; redesigned in ADR-150
- [ADR-150 Player sheet design](ADR-150-P6-Player-Sheet-Design.md): team-color card, season grid, Easy/Fair/Tough weeks, how much he plays; grid reshaped by ADR-152, ring dropped by ADR-154
- [ADR-152 Season grid and value tiers](ADR-152-P6-Season-Grid-And-Value-Tiers.md): one 18-week grid on the sheet (Coming up folded in), Rankings tiers as 10-point bands, Why with one arrow

## Accuracy (P6)
- [ADR-155 Accuracy leads with trust](ADR-155-P6-Accuracy-Trust-First-Advice-Below.md): the miss first, the lineup-call record below it; weeks and positions, nothing else
- [ADR-156 Lineup calls replayed, then saved](ADR-156-P6-Lineup-Calls-Replayed-Then-Saved.md): past weeks rebuilt; the last suggestion before each kickoff saved from now on
- [ADR-157 Accuracy: who counts, compared with what](ADR-157-P6-Accuracy-Who-Counts-And-Compared-With-What.md): rostered players who played, every week; against the usual week and a season-average guess
- [ADR-158 Accuracy weeks and model version](ADR-158-P6-Accuracy-Weeks-And-Model-Version.md): a new week from its first game, backtest labels on every row, no version switch
- [ADR-159 Accuracy for new leagues](ADR-159-P6-Accuracy-For-New-Leagues.md): 2022-2025 results when empty, past weeks filled in on connect
- [ADR-160 Accuracy as a wall of posters](ADR-160-P6-Accuracy-Poster-Wall.md): four posters, lineup calls first, no tables, works from before week 1; changes ADR-155's order and ADR-158's week rows; an exception to DESIGN.md on this screen

## Settings (P6)
- [ADR-161 Settings is one page, leagues first](ADR-161-P6-Settings-One-Page-Leagues-First.md): Leagues, Connections, Appearance and app, Account last
- [ADR-162 A league is one row that opens a panel](ADR-162-P6-Settings-League-Row-And-Panel.md): team picker, Refresh league and Unfollow inside the panel
- [ADR-163 Sign out lives in Settings](ADR-163-P6-Sign-Out-Only-In-Settings.md): removed from More and the desktop league menu; amends ADR-112 and ADR-117
- [ADR-164 ESPN "Disconnected"](ADR-164-P6-ESPN-Disconnected-State.md): a deliberate disconnect is its own state, not an expired sign-in
- [ADR-165 Settings look](ADR-165-P6-Settings-Look-Docked-Panel.md): docked panel in the app's cards, app install card, short confirm boxes
- [ADR-166 The phone's More sheet](ADR-166-P6-Phone-More-Sheet.md): grouped sheet, three recent leagues then All leagues, big screen buttons; amends ADR-112, ADR-115 and ADR-163
- [ADR-167 Settings desktop columns](ADR-167-P6-Settings-Desktop-Appearance-On-The-Left.md): Appearance moves to the left column; amends ADR-165 and ADR-161
- [ADR-169 Five-button bar](ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md): Home, Lineup, Matchup, Strategy, More; Moves in More; amends ADR-025 and ADR-166
- [ADR-170 Ask button](ADR-170-P5-Ask-Button-On-Every-Screen.md): the AI chat is a button on every screen, not a tab; amends ADR-097
- [ADR-171 What moves are ranked by](ADR-171-P5-Moves-Ranked-By-Playoff-Then-Title-Odds.md): playoff odds until fairly safe (about 75%), then title odds
- [ADR-172 Floating glass tab bar](ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md): a glass pill with a glass Ask button beside it; glass on those two only; amends ADR-110, ADR-112, ADR-169 and ADR-170
- [ADR-174 Future injuries in playoff odds](ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md): average rates by position; players randomly miss games in each simulated season
- [ADR-176 Season simulation](ADR-176-P5-The-Season-Simulation-Is-Written-New.md): written new, player by player; ideas from the earlier project, no code copied
- [ADR-177 How the simulation works](ADR-177-P5-How-The-Season-Simulation-Works.md): best lineups, no guessed moves, whole percentages, no odds for unsupported rules, saved after each sync
- [ADR-178 Where each odds number is used](ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md): Home shows playoff odds, then title odds in the playoffs; moves turn to title odds; amends ADR-171 and ADR-120
- [ADR-179 The odds on Home](ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md): the third dial shows them, record beneath; a trophy marks title odds; amends ADR-120 and ADR-121

## Replaced
Kept for history; the entry says what replaced each one. ADR-017, ADR-028 and ADR-043 above are partly or fully replaced too.

- [ADR-023 Broadcast style](ADR-023-Visual-Broadcast-Style.md): superseded by ADR-032
- [ADR-024 Dark-first theme](ADR-024-Theme-Dark-First.md): **superseded by ADR-101**
- [ADR-025 Bottom tabs](ADR-025-Navigation-Bottom-Tabs.md): Home, Lineup, Matchup, Chat, More; amended by ADR-097 (no Chat until P5) and ADR-104 (desktop sidebar)
- [ADR-032 Sunday War Room style](ADR-032-Visual-Sunday-War-Room-Style.md): flat style with player photos; **superseded by ADR-107 to ADR-110**
- [ADR-033 Name: Sunday War Room](ADR-033-Name-Sunday-War-Room.md): **superseded by ADR-106** (the repo keeps this name until launch)

Up: [Home](../README.md)
