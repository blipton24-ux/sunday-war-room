---
title: "ADR-168: P6 is closed; P5 becomes Strategy, with chat last"
date: 2026-12-28
tags: [adr, phasing, planning, p5]
status: accepted
---
# ADR-168: P6 is closed; P5 becomes Strategy, with chat last

## Context
P6 had redone the shell, six screens, the player sheet and Settings by 2026-12-24 (PR #4 to #16, all merged). Left on its list: Trades (deferred 2026-12-20), Sign in and Onboarding, "Chat ready", and the season simulation behind Home's third gauge. Trades, playoff odds, tendencies and the assistant are new features rather than a restyle, and sign-in depends on a real address.

## Options considered
The order inside Strategy, on the same question: "Should I trade my WR for two RBs?"

| Option | What happens | Upside | Downside |
|---|---|---|---|
| **A. Chat last** | The assistant arrives after playoff odds and trades exist, and can answer with both | Built once, on finished tools | The assistant arrives last |
| B. Chat first | It can only answer with points per week | The assistant arrives soonest | Reworked as each feature lands |

## Decision
Decided by the owner on 2026-12-28.

1. **P6 is closed.** Everything built in it is merged.
2. **Sign in and Onboarding** (P6 step 11, with backlog U-37) **moves to P8**, the launch phase.
3. **P5 is widened** from "AI assistant + strategy tendencies" to **Strategy** (how do I win this season?), is next, and keeps its number. It is built in seven parts, each its own run of [the loop](../Process.md):

| # | Part |
|---|---|
| 1 | Playoff odds (left over from P6 step 2, [ADR-120](ADR-120-P6-Home-Rings.md)) |
| 2 | Strategy screen |
| 3 | Trades (was P6 step 6, [ADR-048](ADR-048-Trades-Lineup-Impact.md)) |
| 4 | Season-long waivers |
| 5 | Move builder |
| 6 | Tendencies and track record |
| 7 | Ask, the AI chat ([ADR-018](ADR-018-AI-Agent-With-RAG.md); P6 step 12 "Chat ready" folds into this) |

4. Then P7 Yahoo, then P8, otherwise unchanged.

What each part holds is in the [P5 Build Plan](../Build-Plan/P5-Build-Plan.md). How each feature works is decided in that part's own Shape.

## Why
- Sign-in is not a feature inside the app, and it needs the real address, Google and Resend setup that arrive in P8.
- Chat last lets its answers use playoff odds and trade impact.

## Trade-offs accepted
- **Sign in and Onboarding must be done before anyone other than the owner uses the app.** Until then both keep their old layout, and U-37 stays open.
- The assistant arrives last.
- With the season nearly over, testing is mostly by replaying past weeks.
- Closing P6 is not a check: V-01 (every screen on a real phone), which the P6 plan wanted before the merge, stays open in [Verification Gaps](../Build-Plan/Verification-Gaps.md).

Related: [P5 Build Plan](../Build-Plan/P5-Build-Plan.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Features by Phase](../Specs/Features-by-Phase.md) · [ADR-049](ADR-049-Phases-Reordered-ESPN-First.md) · [ADR-095](ADR-095-P6-UI-Before-P5.md) · [Decisions index](INDEX.md)
