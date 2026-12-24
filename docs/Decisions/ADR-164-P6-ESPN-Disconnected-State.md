---
title: "ADR-164: A deliberate ESPN disconnect says Disconnected, not expired"
date: 2026-12-24
tags: [adr, p6, settings, espn]
status: accepted
---
# ADR-164: A deliberate ESPN disconnect says Disconnected, not expired

## Context
Disconnecting ESPN while a followed league uses that login sets the account to `needs_reconnect`, the same status as cookies ESPN refused, so the app says the sign-in expired. Found by reading the code on 2026-12-24, not yet reproduced. The Settings redesign proposed a fix as a recommended default, which the owner accepted by approving the plan; it was not a choice between presented options.

## Options considered
Only the default was put to the owner. The other row is today's behaviour, for comparison.

| Option | What happens, on the same example (a manager with one private ESPN league taps Disconnect) | Upside | Downside |
|---|---|---|---|
| Today | Settings and a banner say the ESPN sign-in expired | Nothing to build | Untrue, and reads as a fault |
| **A separate "disconnected" state** | ESPN reads "Disconnected" with a Connect link; no expired banner; the league pauses and says why | Says what happened | One more account status to handle everywhere the old one is |

## Decision
A separate "disconnected" state (owner, 2026-12-24, by approving the plan):
- Settings shows ESPN as "Disconnected" with a Connect link; no expired banner.
- The stored cookies are still deleted.
- Leagues that used that login still pause, and say why.
- Reconnecting clears the state.

A refused login is still "expired" ([ADR-051](ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md)). An account no followed league uses is still removed outright.

## Why
The app should not report an expiry the manager caused on purpose.

## Trade-offs accepted
Every check for `needs_reconnect` (league screens, Home, the banner, the league menu) has to decide what a disconnected account does. The status is a text column, so no database migration is expected.

Related: [Settings screen](../Specs/Settings-Screen.md) · [ADR-051](ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md) · [ADR-052](ADR-052-Credential-Encryption.md) · [Decisions index](INDEX.md)
