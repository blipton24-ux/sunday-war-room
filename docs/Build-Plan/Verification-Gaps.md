---
title: "Verification Gaps"
date: 2026-11-09
tags: [build-plan, testing, qa]
---
# Verification Gaps

## Purpose
Things that are **built but not yet seen working** in a real browser or with real services. Each was covered by type checks, unit tests or API tests, but nobody has watched it work end to end. This is different from the [Improvement Backlog](Improvement-Backlog.md), which lists things we know we want to change.

## What to check next
The checks that need the least and prove the most, as of 2026-12-21:
1. **Thursday 2026-12-24 to Monday (week 16), worker running:** V-70 (lineup calls saved), V-47 (inactives), V-59 and V-69 (live scores move), V-48 (news).
2. **Any time on a real league:** V-60 to V-62 and V-66 (Waivers), V-67 and V-68 (player sheet), V-55 and V-61 (links to the platforms), V-65 (week 11 filled in).
3. **One sitting with a real phone:** V-01, V-50, V-54, V-57, V-58.
4. **Not before P8** (needs a public address or accounts): V-12, V-13, V-16 to V-19, V-26, V-30, V-40, V-51, V-53.

## How to use it
- When an item is tested, fill in the date and result, and move the row to **Verified** at the bottom. If the test finds a bug, fix it or add it to the backlog, and link it here.
- IDs are permanent (`V-`). Add a row whenever something ships without being watched working.
- Most items belong in the Playwright end-to-end tests ([P1 Build Plan](P1-Build-Plan.md) step 14). The column says which ones need a person or real credentials instead.

## Flagged after the P1 step 11 check (2026-11-09)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-01 | **Every screen on a real phone.** Phone-sized layout, touch targets and overflow are now tested at 390 and 360 px in an emulated iPhone (V-P12). Not covered: a real device's safe areas, real touch, Safari. | Emulation isn't a device | One look on a real phone, in both themes | By hand, real phone | Open |

## Also not yet seen working
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-11 | **Accuracy page with real grades.** Fixture grades are tested (V-P12). Not yet seen: grades from genuinely pre-kickoff projections during a real week. | No genuine grades exist yet | After the first real week is graded | By hand | Open |
| V-12 | **Real "Sign in with Google"** | No Google OAuth credentials yet | Create a Google OAuth client, sign in on localhost, then on the deployed site | By hand | Waiting on credentials |
| V-13 | **Real magic-link email** through Resend (delivery, spam folder, link works once, 10-minute expiry) | No Resend key yet; locally the link prints in the terminal | Send to a real inbox; reuse the link to confirm it is refused | By hand | Waiting on API key |
| V-15 | **Better Auth after upgrades**: its schema check warns that `user_id` is an integer, harmless today | Can only be checked when Better Auth is upgraded | After each upgrade: `npm run auth:schema` and one sign-in | Each upgrade | Open (backlog P-05) |

## Not yet seen working: P6 step 1 build (2026-12-17)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-50 | **Pull-to-refresh on a real phone** (installed app and Safari): the circle follows the finger, release past the line reloads | Playwright can't drag touches reliably; no phone check yet | Pull down at the top of Home on an iPhone and an Android phone | By hand | Open |
| V-51 | **The new No Huddle icon on home screens**: Android's maskable crop and the iPhone icon | Icons generated and size-checked only | Install on both phones (with V-16, V-17) | By hand | Open |
| V-52 | **"Couldn't update" banner**: a refresh that fails while data is on screen keeps the data and offers Retry | Hard to make only the refresh fail in the shared test stack | Stop the API with a screen open, then wait for the next poll or pull to refresh | By hand | Open |
| V-53 | **The restyled emails** (light laminate card, Volt button) in real inboxes | No Resend key yet (V-13) | With V-13 | By hand | Open |
| V-71 | (Was a second V-50.) **Home's rows the test league never shows** (ADR-121, ADR-122): a questionable starter with its call time, "News on your players", "Other leagues" with a second league (its line, dot color, and moving right after "Before kickoff" when it has a deadline today), "You're set", a league needing reconnect, and the Monday/Tuesday order with last week first | The rules are unit-tested (`web/src/lib/home.test.ts`, `api/tests/unit/test_home.py`) and the endpoint tested with two leagues; the end-to-end league has one league, no questionable plan and no news | Look at Home on the owner's two real leagues on a Sunday morning and on a Tuesday | By hand | Open |

## Not yet seen working: P6 Waivers build (2026-12-18)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-60 | **Waivers "This week" with data**, and the bench upgrade rules (backup RB and WR kept) on a real roster | The e2e seed has no 2.1.0 week projections for free agents, so This week shows "Projecting free agents"; the unit tests cover the rules | Open Waivers on a real synced league, tap This week; check a bench swap never drops the last RB or WR | Real league | Open |
| V-61 | **"Add on Sleeper" / "Claim on ESPN" links** open the free-agent page | Links are built from the league id; the platforms' own pages were not opened | Tap the button on a real Sleeper and a real ESPN league | Real leagues | Open |
| V-62 | **The Waivers player sheet with a free agent who has a week projection**: points, range, the "Why" reasons and the last-5 chart together; and switching the desktop panel by clicking a lineup or bench row | The e2e seed has no week projection for free agents and only one add, so the sheet shows "No projection yet" and there is no second row to click | Open Waivers on a real league on a game week, tap the best add and a bench upgrade | Real league | Open |

## Not yet seen working: P6 step 3 Lineup build (2026-12-17)
| # | Gap | Why it's open | How to check | When | Status |
|---|---|---|---|---|---|
| V-54 | **Coming back from Sleeper on a real phone** (ADR-124): tap Open Sleeper, make the swap in the Sleeper app, switch back; the card says "Checking Sleeper…" and then shows "You're set" | The E2E test fires the "page visible again" event by hand; a real app switch (and the installed app) wasn't tried | On an iPhone and an Android phone, with the Sleeper app installed, on a week with a swap | By hand, real phone | Open |
| V-55 | **Open ESPN goes to the right team page** (`fantasy.espn.com/football/team?leagueId=…&teamId=…&seasonId=…`) | Only the link's text is tested (unit test); no real ESPN page opened | Tap Open ESPN on the owner's league with a swap showing | By hand | Open |
| V-56 | **The quiet states on screen**: "You're set", the finished week's result line, the Questionable advice row, and the "Couldn't update" banner after a failed check | The E2E league is mid-Sunday with two swaps and no Questionable plan; these are tested as logic only (`weekResult`, `callLines`) | A week with no swaps, a finished past week, and a week with a Questionable starter; stop the API after tapping Open Sleeper | By hand, next game days | Open |
| V-57 | **Swiping the player sheet down** on real touch (the grab zone is now 44 px, 2026-12-18; synthetic touch passes, real finger still unseen) | Playwright can't drag touches reliably (as V-50) | Open a player on a phone and swipe the top strip down | By hand, real phone | Open |

## Not yet seen working: P6 step 4 Matchup build (2026-12-19)
| # | Gap | Why it's open | How to check | When | Status |
|---|---|---|---|---|---|
| V-58 | **The scoreboard shrinking on a real phone** (ADR-129): the board follows your finger, the slim strip fades in, a half-way stop settles open or slim, and nothing jumps on iPhone's bounce at the top or under the status bar | Playwright scrolls by script; it can't feel the drag, the bounce or the notch | Open Matchup on a phone, scroll slowly, let go half way, scroll to the very top and pull | By hand, real phone | Open |
| V-59 | **Live Sunday**: the projected total never reads below the live score (backlog U-07), and Around the league's scores, chances and LIVE tags move with the games | The E2E world has one frozen game clock | Watch Matchup through a real game window | A Sunday with games | Open |
| V-63 | **States not seen in the browser** (QA 2026-12-19 saw the past weeks, a future week and 320 to 1280 in both themes: all fine): the "needs 7.7 to win" line, a finished week's "Won by" on the board, the clocks-down banner, no opponent ("No game for you this week") | The seeded league is mid-Sunday with an opponent; the wording is unit tested but the screens were not driven | Seed a Monday night, a finished week and a bye week, or wait for them | Monday night, a bye week | Open |
| V-64 | **Reading it with a screen reader**: one sentence per row ("RB: S. Barkley 12.4, live, ... against B. Robinson, projected 17.6"), the slim strip's "Matchup: ..." line, Back to my matchup | Axe checks names and roles, not how it sounds | VoiceOver or TalkBack through Matchup | By hand | Open |

## Not yet seen working: P6 polish (ADR-145, 2026-12-19)
| # | Gap | Why it's open | How to check | When | Status |
|---|---|---|---|---|---|
| V-65 | **A missed past week fills in on a real league**: week 11 has no stored roster in both real ESPN leagues, so Lineup and Matchup show nothing for it | The fix (`final_through_week`: every past week not yet synced after it ended is fetched) is tested on the synthetic Sleeper league only | After the next sync of a real league, open Lineup and Matchup on week 11 | Next real sync | Open |
| V-66 | **Waiver rows on a real league**: up to 3 per list, each with its rank, Value and its own Add button, at 360 px | The seed has one lineup add and no bench upgrade; the e2e test feeds made-up rows, which Rankings does not list, so their rank and Value are blank | Open Waivers on a real league with several adds | Real league | Open |

## Not yet seen working: P6 player sheet (ADR-150, 2026-12-20)
| # | What | Why not yet seen | How to check | Needs | Status |
|---|---|---|---|---|---|
| V-67 | **Easy, Fair and Tough Season grid tiles (weeks to come)**: green, amber and red tints with their word | The seed's past games are all against one made-up opponent, so no defense can be ranked and every tile is plain | Open a player's sheet on a real league | Real league | Open |
| V-68 | **How much he plays with carries and red zone touches**, and the season grid with a bye and a missed week | The seed has snap shares and targets only, no carries, red-zone counts, byes or missed weeks | Open a running back's sheet on a real league | Real league | Open |

## Not yet seen working: Lineup live points fix (2026-12-20)
| # | What | Why not yet seen | How to check | Needs | Status |
|---|---|---|---|---|---|
| V-69 | **Lineup moves with a live game**: each live row's points and the "so far" note beside Starters match Matchup and the platform, and change every 45 s without a reload (Lineup now reads the platform's points from the matchup row and polls while a player is mid-game) | Checked on the owner's three real leagues mid-Sunday by calling the services (starters' sum equals the platform score in all three), and in the E2E world with one frozen game clock; the rebuilt app was not watched through a game window | Rebuild, open Lineup during a game and watch a player score | A Sunday with games | Open |
| V-70 | **Lineup calls saved over a real week** (ADR-156): the last row in `lineup_snapshots` before each kickoff holds the calls Lineup showed, and a swap made on Sleeper or ESPN shows in the next row after a sync. Checked 2026-12-21 on a copy of the real database only | Needs a week with the worker running on this version | By hand: compare Lineup with the table before and after a kickoff | 2026 week 16, from Thursday 2026-12-24 | Open |

## Not yet seen working: P6 Accuracy (ADR-160, 2026-12-21)
| ID | What | Why not yet | When | How | Status |
|---|---|---|---|---|---|
| V-72 | **Accuracy with saved calls**: "you made it" and "you skipped it" on calls saved before kickoff, and a week's strip while its calls are still to play. Seen only with made-up data in the browser and in tests. | Week 16 is the first week with saved calls | After week 16's games (2026-12-24 to 12-29) | The real app, by hand | Open |
| V-73 | **Past weeks filled in for a league connected mid-season**, end to end through the worker. Checked by calling the fill-in directly on a copy of the real database (105 s, rows within 0.3 points of the old backfill). | Needs a new league connected to the running app | At release | Connect a second league, watch the "still filling in" line clear | Open |

## Not yet seen working: Settings and the More sheet (ADR-165 to ADR-167, 2026-12-24)
Built, reviewed and tested 2026-12-24 on branch `p6-settings`; merged 2026-12-24 (PR #16). These need a real device or real service.

| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-74 | **The iPhone install steps on a real iPhone.** The sheet says tap Share in Safari, then Add to Home Screen; newer Safari may hide Share inside a menu. | Written for the mockup, not tried on a device | Follow the three steps on a current iPhone and an older one | By hand | Open |
| V-75 | **The More sheet on a real phone:** swiping it closed, and the keyboard over the league search (the results and the box stay visible). | Mockup only, mouse and emulated sizes | On an iPhone and an Android phone, with more than 8 leagues | By hand | Open |
| V-76 | **Settings and More on a real iPhone and Android phone:** safe areas, screen reader, the native team picker (swipe and keyboard are V-75). | Emulated sizes only | Use both screens with VoiceOver and TalkBack and pick a team | By hand, real phones | Open |
| V-77 | **The real install prompt and installed state** in Chrome, Edge and on Android, from the redone app card. | No real install done | Click Install, finish it, reopen Settings and check for "App installed" | By hand | Open |
| V-78 | **Disconnect, expiry and reconnect against real ESPN.** | Only a stand-in so far | On a real ESPN league: disconnect, reconnect, and let a sign-in expire | By hand | Open |
| V-79 | **Model preview in the new layout with a real unshipped model.** | Seen with a made-up one | Open Settings while a model is in preview and switch it | By hand, owner | Open |
| V-80 | **Refreshing and switching leagues during live games.** | No live games during Test | Refresh and switch leagues from More and Settings during games | By hand | Open |

## Not yet seen working: floating glass tab bar (ADR-172, 2026-12-28)
Built, reviewed and tested 2026-12-28 in Edge and Playwright WebKit, both small fixes done and retested; merged 2026-12-28 (PR #17); in the local live app 2026-12-29 (with PR #18); not deployed publicly. Nothing here has been checked on a real device.

| ID | What | Why not yet | How to check | When | Status |
|---|---|---|---|---|---|
| V-81 | **The glass bar on a real iPhone:** the blur and tint, and whether labels stay readable over moving rows. | Needs the build and a device | Scroll long lists in both themes, and with Reduce Transparency and Increase Contrast on | By hand, real phones | Open |
| V-82 | **The bar against the iPhone's home bar** (safe area), in Safari and installed. | Emulation isn't a device | Look at the last row and the buttons on each screen | By hand, real phones | Open |
| V-83 | **Scrolling smoothness with the blur** on a real iPhone and Android phone. On Android also check the bottom inset, which can change as Chrome's bar slides away. | On a laptop the blur made no clear difference to frame times, with the processor slowed up to 6 times; a phone's graphics chip is still untested | Scroll Rankings quickly and watch for stutter and for the bar jumping | By hand, real phones | Open |
| V-84 | **The on-screen keyboard with the floating bar.** | A desktop browser has no keyboard | Type in Rankings search and pick a trade team on a real iPhone and Android phone | By hand, real phones | Open |
| V-85 | **Large text on a real phone with the bar.** | Only the browser's default font size was emulated | Set the largest text size and open each screen | By hand, real phone | Open |
| V-86 | **Tapping a More screen as the signal drops, in the installed app.** | Failures were only simulated | Turn on airplane mode as you tap, then off; check which tab is lit | By hand, installed app | Open |

## Not yet seen working: the installed app (P1 step 12, 2026-11-09)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-16 | **Installing on Android**: Install button → Chrome's dialog → icon on the home screen → opens full screen. Also: the maskable icon's crop looks right (circle and squircle), and long-pressing the icon shows the Lineup and Matchup shortcuts. | Needs a phone. In desktop Chrome the button appeared (Chrome considered the app installable), but the install itself wasn't completed. | Install on an Android phone against the deployed site | By hand, real phone | Open |
| V-17 | **Installing on iPhone**: Share → Add to Home Screen, the icon (apple-icon), the "Installed" card. Also the full-screen layout: the header isn't hidden under the status bar or notch (safe-area padding), and the bottom tabs clear the home indicator. | Needs an iPhone. Desktop layout was measured unchanged, but safe areas are 0 there. | Install on an iPhone; check the top and bottom edges in both themes | By hand, real iPhone | Open |
| V-18 | **Signing in inside the installed iPhone app.** A magic link opens in Safari; the installed app may not share that sign-in. | Needs an iPhone. This is a suspected iOS behavior, not a confirmed bug. | Install, sign out, request a link from inside the app, tap it in Mail | By hand, real iPhone | Open (backlog P-07) |
| V-19 | **A new version reaching installed users.** The worker takes over right away (`skipWaiting` + `clients.claim`), which is safe for content-hashed files, but no update has happened yet. | Only one version exists | After the second deploy, open the app on a device that has the first version | By hand, after step 16 | Open |
| V-20 | **Bad-signal behavior.** Offline (no connection) is tested in a real browser (V-P12). Not tested: a very slow connection where a request neither succeeds nor fails, and airplane mode on a phone. | Playwright offline mode only fails requests | Throttle to a very slow connection; airplane mode | By hand | Open |
| V-22 | **Installing from desktop Chrome or Edge**: the app opens in its own window with no browser bars. | Not completed | Click Install in Settings on a laptop | By hand | Open |

## Not yet seen working: the containers (P1 step 13, 2026-11-09)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-23 | **Images on other processors** (Apple Silicon, ARM servers). Only built and run on this PC's x86 Docker. | One machine | Build and run on an ARM machine, or build multi-platform in CI; check what the hosting platform builds | CI / hosting platform | Open |
| V-25 | **Restart and recovery**: stopping and restarting the stack keeps data (the `db-data` volume) and the worker resumes; a worker or api crash restarts under the hosting platform's rules. | Only a clean first start was tried | `docker compose down` then `up` (without `-v`); kill the worker mid-sync | By hand; hosting platform (P8) | Open |
| V-26 | **Production settings**: the images with real secrets, a public HTTPS address, a real Resend key and Google OAuth. Locally everything ran with development secrets on `localhost`. | No domain or credentials yet | Deploy (P8) and sign in with both methods | Deploy | Open |
| V-27 | **The container browser experience**: pages were fetched with `curl` and a browser earlier against the non-container build, but the container's `localhost:3000` site wasn't opened in a browser. | Efficiency; same code | Open it once in a browser after `docker compose up` | By hand | Open |

## Added in step 14 (2026-11-09)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-28 | **Safari / WebKit.** The end-to-end suite runs in Chromium only; every iPhone browser uses WebKit. | Not in the suite yet | Add a WebKit project in CI (backlog P-14) and look on an iPhone | CI + real iPhone | Open |
| V-29 | **Keyboard-only and screen-reader use.** Axe checks about a third of accessibility problems automatically ([ADR-041](../Decisions/ADR-041-Accessibility-Standard.md)). | Needs a person | Tab through every screen; listen with VoiceOver or NVDA | By hand | Open |
| V-30 | **Rate limits behind a real proxy.** Better Auth limits sign-in links per IP; behind the hosting proxy every visitor may look like one address unless it reads the forwarded-IP header (backlog P-13). | Only tested on localhost | Request several links from different networks on the deployed site | Deploy (P8) | Open |

## Added in P2 (2026-11-09)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-33 | **Sleeper's codes and transactions against a real league.** The transactions fixture is hand-written in the shape documented at docs.sleeper.com, and three code meanings are assumed: `waiver_type` 0/1/2 = rolling / reverse standings / FAAB; `waiver_day_of_week` 0 = Monday; `trade_deadline` is a week number. The raw values are stored so a wrong mapping can be corrected without re-syncing history. | No real league's transactions recorded | Sync a real league with known settings (priority with a claim window, and a FAAB league) and compare with what Sleeper's app shows | By hand, real league | Open |
| V-34 | **Waiver times and bid guide on a real league.** "On waivers until about …" is the drop time plus the league's claim days; platforms actually run waivers at a set hour (and Sleeper may also lock players whose game has started). The FAAB bid guide (5% of what's left per point a week added, capped at 60%) has not been compared with real bids. | Demo data only | Compare with Sleeper's app for a few dropped players; look at a league's past winning bids | By hand, real league | Open |
| V-35 | **A real NFL Sunday.** The live tick has run only against a fake scoreboard and recorded Sleeper data; ESPN's in-progress format is derived from its scheduled/final format (no game was live when it was recorded). Unchecked: how quickly Sleeper updates matchup points mid-game, ESPN's halftime/overtime/delay states, and that the worker's one-minute cadence keeps up with every followed league. | Built on a Tuesday | Run the stack during a Sunday window with a real league: watch the worker log and the Matchup screen for a few games; record a live scoreboard response as a new fixture | By hand, real Sunday | Open |

## Added in P3 (2026-11-10)
Everything ESPN-shaped was written from earlier knowledge of the API and tested on **synthetic, scrubbed responses** (`api/tests/espn_fixtures.py`); no real ESPN response has been recorded yet. P3 step 15 (the owner's real private league) is where these are proven.

| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-36 | **ESPN's real response shapes.** Field names and nesting for the league, teams, rosters, matchups (`appliedStatTotal`, `pointsByScoringPeriod`, `rosterForCurrentScoringPeriod`), transactions (`mTransactions2`) and the fan profile; the lineup slot ids; ESPN's numeric team ids (`proTeamId`) and the D/ST id rule `-(16000 + proTeamId)`; whether `mBoxscore` + `scoringPeriodId` returns what the matchup mapping expects. A wrong guess fails loudly (schema error), not silently. | No real ESPN response recorded | Run `connect`, then a sync, on the owner's private league; scrub and commit a recorded copy as a new fixture | Real league (P3 step 15) | Open |
| V-37 | **Our scores against ESPN's own.** The scoring map (step and bonus shapes, per-position values, open-ended field-goal ladders, touchdown groups, `YA399` = 350-399) is from earlier work. The "last field-goal band covers longer kicks" rule and the touchdown-group rule are the least certain. | No real finished week to compare | For one finished week, score every starter with our rules and compare with ESPN's per-player totals (golden test, within 0.01); record gaps in the Backtest Report | Real league (P3 step 15) | Open |
| V-38 | **How ESPN answers expired cookies.** We treat 401/403 with cookies as "refused" and a 404 from the fan profile as "not signed in". ESPN might redirect, return 200 with an anonymous profile, or behave differently for `espn_s2` (expired) vs `SWID` (wrong). | Can't expire a real cookie on demand | Sign out of ESPN, then sync with the saved cookies; check the status flips to "needs reconnect" | By hand | Open |
| V-39 | **The cookie guide in each browser.** The steps for Chrome, Edge, Firefox and Safari and the picture (a schematic, not a screenshot) were written from memory of each browser's developer tools; menu names change. Rewritten in more detail 2026-11-12 after the owner followed them in Edge on Windows: there the Application tab was behind the **+** (add a tool), not the » overflow, so the Edge steps now say so. Only that one Edge run has been seen; Chrome, Firefox and Safari wording, and other Edge versions, are unchecked. Browsers we don't recognise get the Chrome steps as a best guess. Whether `espn_s2` should be pasted URL-encoded (as browsers store it) or decoded is untested against ESPN. | Not followed against live ESPN | Follow the guide in each browser with a real account; connect | By hand, 4 browsers | Open |
| V-40 | **"Email me a link" through Resend.** Built and tested (a locally logged link), but a real send needs a Resend key and, off this machine, a verified domain. | No domain until P8 | Send to the owner's own address with a real key | By hand | Open |
| V-41 | **Waivers, trades, lineup and live on an ESPN league.** Sync is tested end to end on ESPN data, but the feature screens have not been exercised on an ESPN league (the synthetic roster mostly has players our list doesn't know). Also unchecked: how many real ESPN players fail to match and fall to the name fallback or stay unmapped (`unmapped_players` in the sync log). | Needs a real roster | Use every screen on the owner's league; read the sync log's unmapped list | Real league (P3 step 15) | Open |
| V-43 | **The scheduled nflverse job with the new downloads.** The ingest now also fetches weekly injury reports and weekly rosters (reserve lists). The ingest function was run by hand against real nflverse for 2021-2026 (58,151 injury rows) and its tests pass, but the worker's own daily run hasn't been watched with them. | The daily job runs at its own time | After the next scheduled run, check `injury_reports` has the current week and the job log shows `injury_reports=` | Worker log, `injury_reports` table | Open |
| V-42 | **ESPN rate limits and blocking.** The client retries 429/5xx politely and polls only during game windows, but ESPN's real limits for a shared server address are unknown. | Unofficial API | Watch the worker log for 429s over a real Sunday; see V-35 | Real Sunday | Open |

## Added in P4 (2026-11-13 to 2026-12-01)
| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-45 | **Betting lines kept fresh by the daily ingest.** The lines were back-filled by hand for 2021-2026 (all games to week 10 of 2026 have one); the scheduled job now writes them too, but its run has not been watched. Lines move during the week, so a projection uses whatever was stored at its last compute. | The daily job runs at its own time | After the next 10:00 UTC run, check `nfl_games.spread_line` for next week's games | Worker log, `nfl_games` | Open |
| V-47 | Late injuries on a real Sunday (P4 step 10d, ADR-074): `late_injury_job` sees inactives for teams kicking off within two hours, sets the game-day status, and the recomputed projections show 0 before kickoff; the Sleeper fetch runs at 11:45 Eastern | ESPN's feed was seen carrying inactives 71-80 minutes before kickoff (2026-11-29) and reading it works (2026-12-01); the poll itself is tested only with recorded shapes | Run the worker through a Sunday; compare game-day statuses with the announced inactives | A game Sunday, worker running | Open |
| V-48 | Player news on the screens through a game week (P4 step 10f, ADR-083): `news_job` on the worker's schedule archives new notes every 3 hours, midweek practice notes show as this week's news, and a player's line switches to the next week's note after his game | One real refresh run by hand (701 players, 6,196 notes) and tests on recorded shapes; the schedule and the screens (10g) not yet seen | Run the worker through a game week and look at the lines in the browser | A game week, worker running | Open |

## Not yet seen working: playoff odds (P5 part 1, 2026-12-28)

| ID | What isn't verified | Why not | How to test | Where | Status |
|---|---|---|---|---|---|
| V-87 | **Playoff odds through a real regular season.** | All saved leagues are already in their playoffs, so the proof is from replays only | Watch the odds week by week and compare with who got in | A real regular season, September 2027 on | Open |
| V-88 | **An ESPN median-game field.** None was seen, so an ESPN league's weekly game against the median may be missed. | Not confirmed by the builder's read-only check against real replies, 2026-12-28 | Read the settings of a league that plays the median | A real ESPN league with it on | Open |
| V-89 | **Sleeper's division fields.** | Not confirmed by the builder's read-only check against real replies, 2026-12-28 | Sync a league with divisions and compare each team's | A real Sleeper league with divisions | Open |
| V-90 | **What Sleeper's playoff seed-type values mean** (1 is treated as reseed). | Not confirmed by the builder's read-only check against real replies, 2026-12-28 | Compare the setting with the league's real bracket | A real Sleeper league in its playoffs, per value | Open |
| V-91 | **Whether Sleeper returns pairings for future regular-season weeks.** | Not confirmed by the builder's read-only check against real replies, 2026-12-28 | Ask for a later week during a regular season | A real Sleeper league, September 2027 on | Open |
| V-93 | **"Champion" and "Out" on Home for a real finished league.** | Built, not yet watched | Sync a finished league and compare with its real bracket | A real league after its final | Open |
| V-94 | **The odds dial on a real phone.** | No real-device check | Open Home on an iPhone and an Android phone, in each state reachable | By hand, real phone | Open |
| V-95 | **The bracket while Sleeper's records lag its week.** A made-up bracket was refused when rosters showed fewer games than the week implied. | Only a stand-in was used | Sync on the Tuesday the playoffs start and compare records with the week | A real Sleeper league | Open |
| V-96 | **The "Champion" dial in Safari and with fallback fonts.** About 1 px to spare in Verdana. | Only checked in Edge | Open Home for a champion team on an iPhone | By hand, real phone | Open |
| V-97 | **Odds sync time and memory with many real leagues.** | Measured only with 10 copies of one fixture league | Time a sync of many different leagues and watch the sync process's memory | Before many users (P8) | Open |
| V-98 | **ESPN's third-place game is assumed to be labelled as a consolation game.** | Not checked against a real reply | Read a finished ESPN league's final week and check the label | A real ESPN league after its final | Open |
| V-99 | **The end-of-season read when one ESPN follower's login is refused,** on a real league. | Fixed (`db21ce8`) with tests only | After a final, check the champion is saved for a league where one follower needs to reconnect | A real ESPN league | Open |

## Verified
| ID | What | When | How |
|---|---|---|---|
| V-03 | "Projected final" reading below the live score: no longer a known fault. Live points plus the projection for the time left replaced the old number (P2); what is left to see on a live Sunday is V-59 | 2026-12-21 | Merged into V-59 |
| V-44 | Model 1.1.0 on the screens: closed without a check. 1.1.0 was removed on 2026-11-14 and the Accuracy screen will have no version switch (ADR-158) | 2026-12-21 | Closed, not tested |
| V-46 | Model 2.0.0 in shadow: week 13 was seen frozen and graded live; the rest is superseded, since 2.0.0 shipped on a 2026 backtest (ADR-087) | 2026-12-16 | Closed; not watched through a full week of scheduled runs |
| V-P1 | Service worker registers, activates and controls the page in real Chrome (production build) | 2026-11-09 | Chrome: scope `/`, `activated`, controlling |
| V-P2 | Chrome treats the app as installable: the Install button appeared in Settings | 2026-11-09 | Chrome fired `beforeinstallprompt` |
| V-P3 | The worker stores only fixed files: after visiting Lineup, Matchup and Settings it held 20 font/CSS/JS files and its 3 precached files, no `/api` entries, no pages | 2026-11-09 | Inspected Cache Storage in Chrome |
| V-49 | Points over the last starter on Waivers ("+1.9 over last starting DST") and on the trade analyzer's rosters ("+8.0 over last starting RB"); Rankings with the S-curve value (ADR-091); Accuracy on 2.1.0 with the new ranges (79% inside) and defense grades (DST 80%). Found and fixed: the stale "Previewing model 2.0.0" banner, now shown only while a version is unshipped | 2026-12-16 | Chrome, one of the owner's ESPN leagues, week 15 |
| V-P4 | With the web server stopped, loading `/lineup` shows the offline page; after restarting, "Try again" loads the real page | 2026-11-09 | Chrome, server stopped and restarted |
| V-P5 | Manifest, icons, `apple-icon`, SVG favicon, install tags and the `sw.js` no-cache header are served correctly | 2026-11-09 | `curl` against the production build |
| V-P6 | The desktop header and tab bar are unchanged by the iPhone safe-area padding | 2026-11-09 | Measured in Chrome: padding 0, header 62 px, nav offset 61 px |
| V-P7 | `docker compose up` from nothing: migrate runs and exits, api and web become healthy, worker starts. All four migrations ran clean on an empty database. | 2026-11-09 | A separate compose project with its own empty volume |
| V-P8 | First start loads NFL history by itself (queued by the worker, 5 seasons, 9 seconds) | 2026-11-09 | Worker log in the test stack |
| V-P9 | Sign-in, connecting Sleeper, syncing, picking a team and loading every screen work inside the containers; photos served through the image cache (3.7 KB, one-week cache header) | 2026-11-09 | `curl` against the stack |
| V-P10 | A container set up like a public site but using development secrets refuses to run sign-in (HTTP 500 with a clear message); the health check still answers | 2026-11-09 | One-off container |
| V-P11 | All 130 backend tests pass inside the image using exactly the locked package versions, against a real database and Redis | 2026-11-09 | `--target test` image on the stack's network |
| V-P12 | Step 14 end-to-end suite, 62 tests in Edge against the full container stack with a seeded league: first-run onboarding (V-07), every screen with live, bye, questionable and boom states, swaps and alerts (V-02, V-04, V-05, V-06), fixture grades (V-11), phone size at 390 and 360 px with 44 px touch targets (V-01), both themes scanned by axe with no serious findings (V-10), header and Settings actions including unfollow and delete account (V-08, V-09), isolation between users, service worker, offline page and install card (V-20, V-21) | 2026-11-09 | `npm run e2e` in `web/` |
| V-P13 | Playwright runs under Windows Smart App Control using the installed Edge (V-14) | 2026-11-09 | `PW_CHANNEL=msedge` |
| V-P14 | Owner preview and the 10g screens in the browser on the owner's two real ESPN leagues, week 13: Settings switch visible only to the owner, banner, 2.0.0 on Matchup and Lineup, the chance in the injury tag, news and last practice, advice on the Lineup card; a regular user sees no switch or banner (end-to-end, 96 passed) | 2026-12-01 | Owner's browser, http://localhost:3100; `npm run e2e` |
| V-P15 | Step 9 explanations on the owner's real league, week 13 (both ESPN leagues, 2.0.0 preview): the total against his usual, arrows with facts, Out and IR players with only the injury reason, "Scoring outlook" wording | 2026-12-01 | Dry run printed for review, then recomputed and checked by the owner at http://localhost:3100 |
| V-P16 | Missing betting lines estimated (M-38, ADR-085): on 2025 with every line removed the projections land 0.24 points from the real-line ones on average (1.60 without the fix); on the owner's league in week 13 the two games without lines came back near usual (Cousins 20.3 to 13.3) | 2026-12-02 | `python -m app.scripts.check_missing_lines`; week 13 recomputed for both ESPN leagues |
| V-C1 | CI passes on a GitHub runner from a clean state: lint, types, OpenAPI and client checks, 160 backend tests at 99% coverage, 71 web tests, both images build (3 min 48 s), 62 Playwright tests in Chromium (full stack build and tests, 5 min); whole run about 6.5 min | 2026-11-09 | GitHub Actions run 42716212296 on `main` |

Related: [Improvement Backlog](Improvement-Backlog.md) · [P1 Build Plan](P1-Build-Plan.md) · [UI Screens](../Specs/UI-Screens.md) · [ADR-019 Testing](../Decisions/ADR-019-Testing.md)
