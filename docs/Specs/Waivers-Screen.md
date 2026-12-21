---
title: "Waivers screen"
date: 2026-12-18
tags: [spec, p6, waivers]
---
# Waivers screen

## Purpose
Waivers answers "who should I pick up, and who do I let go?": first the free agents who improve the starting lineup, then the ones who improve the bench ([ADR-140](../Decisions/ADR-140-P6-Waivers-Leads-With-One-Call.md), [ADR-141](../Decisions/ADR-141-P6-Waivers-Bench-Upgrades.md)).

## Users
A manager on Tuesday or Wednesday, before waivers run, deciding claims and FAAB bids; sometimes on Saturday, streaming a kicker or defense for one week.

## Behaviour
- **This Week / Rest of Season** switch at the top, opening on This Week (ADR-145; was Rest of season first, ADR-047).
- **The call first**: one card with the best lineup move: who to add, who to drop, the FAAB bid range or claim position, "add now" or "on waivers until Wed 9:00", and the points per week it adds ([ADR-140](../Decisions/ADR-140-P6-Waivers-Leads-With-One-Call.md)).
- **Improve your lineup**: the other free agents who add at least 0.5 points a week to the best lineup, best first, each with the same facts in a shorter row ([ADR-141](../Decisions/ADR-141-P6-Waivers-Bench-Upgrades.md), amended).
- **Upgrade your bench**: free agents who would not start but beat the weakest bench player of a comparable position (RB, WR and TE together; QB, K and D/ST each their own) by at least 1 point a week, shown as a swap ("Add Dowdle 6.8/wk, drop Otton 2.1/wk"). A suggested drop never leaves the roster without a backup RB or WR; QB, TE, K and D/ST backups can be dropped ([ADR-141](../Decisions/ADR-141-P6-Waivers-Bench-Upgrades.md)).
- **League rules**: FAAB left or claim position, and how long dropped players stay on waivers.
- **Nothing is done for the user**: every move is made in the user's fantasy app (read-only, as in P2).

## Design
Approved 2026-12-18 ([ADR-143](../Decisions/ADR-143-P6-Waivers-Design.md); mockup `mockups/p6-waivers-r3.html`, earlier rounds `p6-waivers.html` and `p6-waivers-r2.html`).

- **Phone**: title, rules line in a sentence, This Week / Rest of Season switch, the Volt call card (bid or claim place, what he scores, points over the last starter, "Add on Sleeper" or "Claim on ESPN"), then "Improve your lineup" and "Upgrade your bench", at most 3 rows each, with Scores, Adds and Value columns, the position rank by each name and a compact Add button on every row (ADR-145). Tapping a row opens the player sheet.
- **Desktop**: left column title, rules, switch, call card and both lists; right column the player sheet, opening on the best add and switching on a click, for research before adding.
- **Writing**: no middle dots between words; each row's second line is one sentence ([ADR-142](../Decisions/ADR-142-P6-No-Middle-Dots.md)).
- **States**: "Projecting free agents" while free agents are not projected; "Your team is set" when nobody adds 0.5 a week to the lineup or 1 a week to the bench (when only bench upgrades qualify, the best one is the Best add, ADR-153); a bench section with nobody says so in one line.

![Waivers, phone, FAAB league, light](../screenshots/p6-waivers-phone-faab-light.png)
![Waivers, phone, claim order league, dark](../screenshots/p6-waivers-phone-claim-dark.png)
![Waivers, desktop, light](../screenshots/p6-waivers-desktop-light.png)

Other screenshots: [FAAB dark](../screenshots/p6-waivers-phone-faab-dark.png), [claim order light](../screenshots/p6-waivers-phone-claim-light.png), [desktop dark](../screenshots/p6-waivers-desktop-dark.png).

## Edge cases
- Free agents not projected yet: "Projecting free agents" state (as today).
- Nobody improves the lineup or the bench: "Your team is set".
- Roster not full: no drop suggested.
- League with no waivers: every row says "add now".
- This week with the player on a bye or out: he can't be the call for this week.

## Status
- **Shaped, decided, designed and built** 2026-12-18 (ADR-140 to ADR-144); the player sheet followed 2026-12-19.
- **Shipped** 2026-12-19 (PR #8), then polished the same day (PR #9, [ADR-145](../Decisions/ADR-145-P6-Polish-After-The-First-Screens.md)): opens on This Week, at most 3 rows a list, rank and value on each row, an Add button on every row.
- **Changed 2026-12-20** (PR #11, merged 2026-12-21): when nobody improves the lineup, the best bench upgrade is the Best add ([ADR-153](../Decisions/ADR-153-P6-Best-Add-Falls-Back-To-Bench.md)).
- **Not yet seen on a real league:** V-60 to V-62 and V-66 ([Verification Gaps](../Build-Plan/Verification-Gaps.md)).

Related: [UI Screens](UI-Screens.md) · [Home screen](Home-Screen.md) · [Design System](Design-System.md) · [ADR-047](../Decisions/ADR-047-Waivers-Value-Added.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
