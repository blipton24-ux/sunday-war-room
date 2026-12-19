---
title: "ADR-106: The app is named No Huddle"
date: 2026-12-17
tags: [adr, product, brand, p6]
status: accepted
supersedes: ADR-033 (product name)
---
# ADR-106: The app is named No Huddle

## Context
P6 starts the brand fresh: a new name, then colors, then a logo ([P6 Build Plan](../Build-Plan/P6-Build-Plan.md) step 1a). The name had to be one or two words for marketing, ideally a football term that says what the app does: quick, confident start/sit, waiver and game-day calls. Each candidate was checked for fantasy apps already using it (web and App Store search, 2026-12-17).

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| **No Huddle** | The Week 15 lineup call, made at the line: "Call it at the line" | Says what the app does (fast, sure calls); no fantasy app found with the name | Two words, starting with "No" |
| Play Clock | "Set your Week 15 lineup before the clock hits zero" | Game-day urgency | Only referee timer apps use it, but it promises urgency more than judgment |
| Checkdown | "The safe Week 15 call" | Steady, and "check" your lineup | Can read as timid for bold waiver advice |
| Hot Read | "A fast read on Sunday's news" | Quick reaction | A team-coaching app named Hot Read exists |
| Dime | "Throw a dime with your Week 15 lineup" | One syllable, strong icon | RTSports runs "Dimes Fantasy Football"; reads as money or betting |
| Chains | "Move the chains every week" | Steady progress | "Chainmover: NFL Projections" is close |

Also ruled out: Breakout (Breakout Finder, a fantasy app), Pylon (an NFL fantasy start/sit tool), Hard Count (a fantasy podcast), Audible (Amazon), Cadence (a software trademark), and generic or off-tone terms (Drive, Zone, Slot, Bootleg, Shotgun, Scramble, Stud, Comish, Dynasty, Green 19).

## Decision
The product is named **No Huddle**. The GitHub repo keeps `sunday-war-room` until launch (P8) and is renamed once the domain, trademark and store-name checks pass (backlog P-30). The local folder stays `FFCC/`. The app's own text (wordmark, install name, page titles, email sender) switches in P6 steps 1c and 1d with the new logo.

## Why
- In a no-huddle offense the quarterback calls the play at the line, fast: the app's job is fast, confident calls.
- It was the only strong candidate with no fantasy app already using it.

## Trade-offs accepted
The name is not cleared yet (domain, USPTO trademark, App Store and Play Store): backlog P-30, before public launch. Older notes keep "Sunday War Room" and "FFCC" as history; both mean this project. The flat war-room logo from [ADR-033](ADR-033-Name-Sunday-War-Room.md) is replaced in step 1c.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-033](ADR-033-Name-Sunday-War-Room.md) · [ADR-028](ADR-028-Repo-Name-and-License.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [Decisions index](INDEX.md)
