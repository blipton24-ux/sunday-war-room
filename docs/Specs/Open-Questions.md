---
title: "Open Questions"
date: 2026-11-08
tags: [spec, planning]
---
# Open Questions

## Purpose
Choices nobody has made yet, and when each is needed. Each is decided by the owner (explain → side-by-side → recommend → ask) and becomes a new ADR.

## Questions
### Still open
| # | Question | Needed by | Notes |
|---|---|---|---|
| 14 | What should Trades do? | P5 part 3 | The owner deferred the Trades screen on 2026-12-20 until its features are clearer. Today's screen: ideas plus an analyzer ([ADR-048](../Decisions/ADR-048-Trades-Lineup-Impact.md)). It is now [P5](../Build-Plan/P5-Build-Plan.md) part 3 |
| 23 | At what odds do moves turn to title odds (about 75%), and what happens when a team drops back under it? | P5 part 3 | In the replay, of teams reaching 75%, 16% still missed and 45% later fell back under it. Options: switch once; on at 75% and off below 60% (untested); switch exactly at 75% ([ADR-178](../Decisions/ADR-178-P5-Home-Shows-Playoff-Odds-Moves-Turn-To-Title-Odds.md)) |
| 9 | News sources for the assistant's search (licensing, coverage) | P5 part 7 | Partly answered: ESPN's Rotowire notes, tagged by athlete id, have been archived for every projected player since 2026-12-01 ([ADR-083](../Decisions/ADR-083-P4-Player-News-For-Every-Player-Archived.md)). Open: whether they are enough, and whether they may be used this way in a public app |
| 10 | Embedding model and provider for that search | P5 part 7 | An embedding turns text into numbers so similar notes can be found |
| 11 | How many AI messages a day per user | P5 part 7 | Driven by cost |
| 1 | Which container platform: Railway, Render or Fly.io? | P8 deploy ([ADR-042](../Decisions/ADR-042-Deploy-As-Phase-5.md), [ADR-050](../Decisions/ADR-050-Yahoo-Phase-7-Deploy-Phase-8.md)) | Verify current pricing, managed Postgres with **pgvector**, Redis, deploy-from-GitHub flow |
| 2 | Domain name | P8 deploy | About $10-15 a year. Comes after the No Huddle name checks (domain, trademark, app stores; backlog P-30, [ADR-106](../Decisions/ADR-106-P6-Name-No-Huddle.md)) |
| 6 | Privacy policy and terms page content | Before public launch | Google's sign-in verification needs them too |
| 15 | May a public app show ESPN's player photos? | Before public launch | Read ESPN's terms first (backlog U-06); if not, another image source ([ADR-037](../Decisions/ADR-037-Headshots-Next-Image-Cache.md)) |

### Decided
| # | Question | Decision |
|---|---|---|
| 3 | Repo license and name | All rights reserved ([ADR-028](../Decisions/ADR-028-Repo-Name-and-License.md)); app named No Huddle, repo renamed at launch ([ADR-106](../Decisions/ADR-106-P6-Name-No-Huddle.md)) |
| 4 | Email provider for magic links | Resend ([ADR-029](../Decisions/ADR-029-Email-Resend.md)) |
| 5 | Stats storage | PostgreSQL, bulk-loaded ([ADR-030](../Decisions/ADR-030-Stats-In-PostgreSQL.md)) |
| 7 | Live-score delivery | Polling ([ADR-045](../Decisions/ADR-045-Live-Delivery-Polling.md)) |
| 8 | Live scores source | Sleeper and ESPN's public scoreboard ([ADR-044](../Decisions/ADR-044-Live-Data-Sources.md)) |
| 12 | ESPN cookie capture in a web app | Link first, guided cookie paste ([ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md)), encrypted ([ADR-052](../Decisions/ADR-052-Credential-Encryption.md)) |
| 13 | Player headshots | Next.js image cache ([ADR-037](../Decisions/ADR-037-Headshots-Next-Image-Cache.md)) |
| 16 | Injuries that have not happened yet, in playoff odds | Average rates by position, players randomly missing games in each simulated season ([ADR-174](../Decisions/ADR-174-P5-Playoff-Odds-Use-Average-Injury-Rates-By-Position.md)) |
| 17 | Reuse the earlier season simulation, or write a new one? | Written new, player by player, using its ideas and none of its code ([ADR-176](../Decisions/ADR-176-P5-The-Season-Simulation-Is-Written-New.md)) |
| 22 | How Home shows the playoff odds | The third dial, with the record beneath; "Title odds" with a small trophy in the playoffs ([ADR-179](../Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md)) |

Related: [Improvement Backlog](../Build-Plan/Improvement-Backlog.md) (known improvements, as opposed to open decisions) · [Features by Phase](Features-by-Phase.md) · [ADR-022 Hosting](../Decisions/ADR-022-Hosting-Container-Platform.md) · [ADR-018 AI](../Decisions/ADR-018-AI-Agent-With-RAG.md)
