---
title: "ADR-124: Lineup opens the platform and checks back"
date: 2026-12-17
tags: [adr, design, p6, lineup]
status: accepted
---
# ADR-124: Lineup opens the platform and checks back

## Context
No Huddle is read-only (ADR-001 scope): the lineup change is made on Sleeper or ESPN. The call card said "Make the change in your fantasy app", and the league is re-read from the platform hourly or on pull-to-refresh, so after making the change the user came back to the old swaps for up to an hour.

## Options considered
| Choice | Options, on the same example (two swaps, the user changes them in Sleeper and comes back) | Picked |
|---|---|---|
| Getting to the change | A an "Open Sleeper" / "Open ESPN" button on the call card linking to the user's team; B text only, as today | A |
| Confirming it | A after that button, coming back starts a league refresh: "Checking Sleeper…", then "You're set"; B a "Made the change? Pull down to check" hint; C nothing, the hourly sync catches up | A |

## Decision
The call card ends with an Open button for the league's platform, opening the user's team page there. When the app becomes visible again after that button was tapped, Lineup calls the existing `POST /leagues/{id}/refresh`, shows "Checking Sleeper…" on the card until the sync finishes, then shows the new lineup result. Only that button starts it; a failed refresh keeps the call with the shared "Couldn't update" banner. Without a usable link (no team id), the button is left out and the card says "Make the change in Sleeper".

## Why
- The hardest moment of the Sunday path is switching apps and wondering whether it took.
- It uses the refresh endpoint that pull-to-refresh already uses; the backend needs nothing new.
- Tying it to the button keeps refreshes rare.

## Trade-offs accepted
The exact team-page links for Sleeper and ESPN (web and app) are checked in Build and listed in Verification Gaps until seen on a phone.

Related: [Lineup screen](../Specs/Lineup-Screen.md) · [ADR-123](ADR-123-P6-Lineup-Leads-With-The-Call.md) · [ADR-099](ADR-099-P6-Shared-Screen-States.md) · [Decisions index](INDEX.md)
