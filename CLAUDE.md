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

Vault written and pre-build decisions made (ADR-028 to ADR-033), 2026-11-08. Next: Phase 1 build per
`docs/Build-Plan/P1-Build-Plan.md`. P1 build in progress: steps 1–15 done (backend complete: compose db+redis,
schema, auth, Sleeper adapter, worker + jobs, nflverse ingest, projection model v1 + backtest,
matchup/lineup/accuracy endpoints, committed OpenAPI spec + generated TS client in
`web/src/lib/api`, Next.js app with Better Auth sign-in, onboarding and the P1 screens);
PWA manifest, icons, small service worker and install card); see `api/README.md` and `web/README.md`.
Docker images for api (also the worker and the migration) and web, one `docker compose up --build`).
Step 14 tests done: 160 backend tests (99% coverage), 71 web unit tests, 62 Playwright end-to-end tests (`web/e2e/README.md`). Step 15 (CI) done, green on GitHub (2026-11-09): `.github/workflows/ci.yml` + `docs/Build-Plan/CI.md`. P1 done except deploy. **P2 built (2026-11-10)**: waivers, trade analyzer, live game day (ADR-044..048, `docs/Build-Plan/P2-Build-Plan.md`); 260 backend / 73 web / 81 E2E tests. Phases reordered (ADR-049/050, 2026-11-10): P3 ESPN · P4 improved model · P5 AI assistant + strategy tendencies · P6 UI/UX overhaul · P7 Yahoo · P8 deploy + push alerts. **P3 (ESPN) built and merged to `main` (PR #1, 2026-11-14) except the real-league check** (ADR-050..053, `docs/Build-Plan/P3-Build-Plan.md`): link first with a guided cookie paste for private leagues, a user's own cookies only, Fernet-encrypted credentials (`CREDENTIALS_KEYS`), our own ESPN client and scoring map, a banner and "Reconnect ESPN" state when cookies expire. Everything ESPN-shaped is tested on **synthetic** responses only; **step 15 (the owner's real private league, with his real cookies) is the open item**, and Verification Gaps V-36..V-42 list what it must prove. Never commit real ESPN responses or cookies: scrub first (the repo is public).
**P4 restarted 2026-11-14 as a machine-learning model** (ADR-060, ADR-061, `docs/Build-Plan/P4-Build-Plan.md`): XGBoost predicts each player's stats (volume: targets, carries, pass attempts; efficiency per opportunity), and each league's scoring turns them into points; tested season by season walk-forward on 2022-2025 with settings chosen inside the training seasons, one look at the 2026 weeks before shipping as 2.0.0. The first P4 approach (ADR-054..059: hand-set multipliers, `ModelConfig`, `tune.py`, model 1.1.0 for RBs) was dropped. **Steps 1-2 done (2026-11-14):** P3 merged into `main` (PR #1, merge commit); branch `p4-model` rebased onto it, draft PR #3, CI green; the old model code removed, so the live model is the 1.0.0 method again (backtest reproduces 1.0.0 exactly), keeping the measuring tools (walk-forward backtest with `--compare` over named models in `backtest.MODELS`, `compare.py` bootstrap, startable slice, injury-game marking, stored lines/injury reports/snapshots, version-safe screens). **Step 3 done (2026-11-14):** nflverse data from 2016 (ADR-062), air yards, new tables `depth_chart_weeks` and `player_background` (ADR-063); fixed the daily refresh (2025+ injury files have no `date_modified`). **Step 4 done (2026-11-15):** `api/app/model/ml/features.py` builds the 116-column feature table (one row per player-week, nothing from kickoff on; leak test passes on synthetic and real data); `nfl_games.roof` added; old `features/` signal files deleted. **Step 5 done (2026-11-16):** `xgboost-cpu`, 27 targets (`ml/targets.py`), training with settings picked inside training seasons (`ml/train.py`), `python -m app.scripts.train_ml` → `docs/Build-Plan/ML-Training-Report.md`. **Step 6 done (2026-11-16):** `ml/project.py` (expected stats, minor stats, learned spreads, availability) and spread-aware `scoring.score(..., variance)` (ADR-064); first preview on 2025 full PPR startable: ML 6.17 vs 1.0.0 6.36. **Step 7 in progress:** four-season walk-forward (`python -m app.scripts.evaluate_ml`, about 52 minutes, keep the machine awake), ship rule passes in half, full and standard PPR; Sleeper's past projections as a local benchmark (ADR-066); availability fitted (ADR-068: Questionable and Doubtful projected as if they play less a fitted trim, with `p_play` and chance-weighted `expected`; `injury_reports.played` from snap counts), half PPR startable 5.47 against 1.0.0's 5.72 and Sleeper's 5.48; practice status in the chance he plays (ADR-069). The rest of P4 is planned with every owner decision made except the ship call (ADR-070..077; "Remaining work" in the P4 Build Plan). Step 7c done (2026-11-27): a wider settings grid and training from 2013 both changed nothing beyond chance, neither kept. Step 7d done (2026-11-28): play-by-play counts loaded (`player_week_usage`, `team_week_usage`), but as model inputs they changed nothing, so not kept. Step 7 complete (2026-11-30, ADR-078): 7d-2 folded into step 12 (the owner's league's unscored rules are all defense rules); 7e trimmed to a changed-teams flag, which changed nothing and is not kept. Step 8 done (2026-11-30, ADR-079): ranges per scoring family in `api/app/model/ranges-2.0.0.json` (`python -m app.scripts.fit_ranges`), held-out coverage 79.6-80.0%; live with 2.0.0 in step 11. Step 9 planned (ADR-080: explanations start from his usual projection) and moved after step 10. Step 10 planned (ADR-081: shadow mode beside 1.0.0 until the ship decision, owner preview, minimal screens; pieces 10a-10g in the P4 Build Plan). Step 10a done (2026-11-30): trained models stored in `model_trainings` (`app/services/trainings.py`, worker job `train_model_job`). Step 10b done (2026-11-30): Tuesday retrain through the gate (`retrain_model_job`; owner commands `python -m app.scripts.trainings list | retrain | promote <id>`). Step 10c done (2026-11-30): model 2.0.0 projects in shadow beside 1.0.0 in the hourly compute (`app/services/shadow.py`). The API now imports XGBoost: run it in its container (Linux). Step 10d done (2026-12-01): late injuries (`late_injury_job`, game-day ESPN statuses in `Player.gameday_*`, Sunday Sleeper fetch at 11:45 Eastern). Step 10e done (2026-12-01): the chance he plays in win probability, team totals and start/sit (ADR-082: 50% line, flex placement, jam check); shadow rows never reach a screen (`versions.SHADOW`). Step 10f done (2026-12-01): Rotowire notes for every projected player, archived in `player_news` (ADR-083; `news_job` every 3 hours). Step 10g done (2026-12-01): owner preview (`OWNER_EMAILS` in the git-ignored root `.env`, Settings switch), the chance, news and advice on the screens. **Step 10 complete.** Locally the web app runs on port 3100 (`WEB_PORT`/`BETTER_AUTH_URL` in `.env`: another app uses 3000). Step 9 done (2026-12-01, ADR-084): explanations for 2.0.0 (`app/model/ml/explain.py`): the total against his usual in points, each reason an arrow with one real fact. M-38 fixed (2026-12-02, ADR-085): a game with no posted betting line gets an estimated one from the teams' scoring (`estimate_lines` in `ml/features.py`; check: `python -m app.scripts.check_missing_lines`). P-28 fixed (2026-12-05, ADR-086): a job run past its time limit (`stale_after` in `app/jobs/tracking.py`) is marked failed when read, so a dead worker can't block refreshes. **Step 11 done (2026-12-16, ADR-087): model 2.0.0 is live**, shipped on a backtest of 2026 weeks 1-14 (`python -m app.scripts.look_2026`, `docs/Build-Plan/Ship-Report-2026.md`; half PPR startable 5.60 against 1.0.0's 5.89); screens show `versions.CURRENT_VERSION` (2.0.0), the 1.0.0 method (`projection.MODEL_VERSION`) still runs for kickers, defenses and as fallback; weeks the app missed are backtest rows (`projections.source`), labelled on Accuracy. The worker runs on game days only (P-27: `scripts/game-day.ps1 start|stop|status`, see `api/README.md`). **Step 12 done (2026-12-16, ADR-088): model 2.1.0 is live** for every position: kickers and defenses have their own XGBoost models (`app/model/ml/team.py`, defense counts from play-by-play), tested with `python -m app.scripts.evaluate_team` ([Ship Report K and DEF](docs/Build-Plan/Ship-Report-K-DEF.md)); one training holds all models. Step 13 (rest of season) in progress: 13a done (2.1.0 carried across the remaining weeks, `app/model/ml/rest_of_season.py`), 13c done (ADR-089: ESPN's return date, daily `return_dates_job`, only makes an absence longer); 13b done (`python -m app.scripts.evaluate_ros`: 2.1.0 beats the naive average at every position, QB a tie, so no long-range model); 13d done (points over the last starter on waivers and trade rosters, `value.last_starter_levels`) and a Rankings screen (ADR-090). **Step 13 complete.** After step 13 (2026-12-16): unmatched players linked from nflverse's full player list (M-13), the Rankings value on an S-curve (ADR-091), range spreads per projection band (M-39, ADR-092), defense touchdowns by kind and ESPN's points allowed from play-by-play (M-40, ADR-093: 290 of 293 games match ESPN); U-17 moved to P6. **P4 merged into `main` (PR #3, 2026-12-17)**; V-49 verified, V-46 to V-48 wait for game days. **Next: P6 UI/UX overhaul, before P5 (ADR-095)**, phone-first, on branch `p6-ui`, each screen through the loop. **Windows Smart App Control can block XGBoost: run model work and tests in the `ml` Docker service** (`docker compose --profile tools run --rm ml ...`, see `api/README.md`); compare runs with `app.scripts.compare_ml_runs`. Local tooling: `python -m uv` (installed with pip). The P3 real-league check is partly seen (connect works; score match, waivers/trades/live on ESPN and expired cookies still open in Verification Gaps).
Backend change workflow: edit the API, then `python -m app.scripts.export_openapi` and
`npm run generate:api` (in `web/`), and commit `api/openapi.json` and the generated client together.

## Design System
Read DESIGN.md before visual or UI work: it defines the fonts, colors, spacing, and
aesthetic direction (P6, ADR-103 and ADR-107 to ADR-110). Ask the user before departing from it.
When reviewing or QA-ing UI, flag code that does not match DESIGN.md.
