---
title: "ADR-104: Desktop: a sidebar and two columns"
date: 2026-12-17
tags: [adr, design, ui, p6, navigation]
status: accepted
---
# ADR-104: Desktop: a sidebar and two columns

## Context
P6 is phone-first, but the owner also uses a laptop. [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) gave desktop the phone layout in a centered column with tabs on top.

## Options considered
| Option | What happens, on the same example | Upside | Downside |
|---|---|---|---|
| Centered column | Week 15 Lineup on a laptop looks like the phone, centered, pill tabs above | Half the layout work | Wastes a wide screen |
| **Real desktop layout** | Week 15 Lineup on a laptop: navigation in a left sidebar, starters in the main column, the tapped player's sheet open on the right | Uses the space; compare without closing anything | About double the layout work per screen |

## Decision
On desktop the app uses a left sidebar for navigation and two columns where they help; the player sheet opens as a right-hand panel. Each screen loop designs its phone and desktop layouts. This amends the desktop part of ADR-025.

## Why
- The owner chose a layout that uses a large screen rather than a stretched phone.

## Update 2026-12-18 (owner request)

The 1280 px cap and 720 px main column left wide margins on a large monitor. The cap is now 1600 px with 32 px side padding, the main column takes the remaining width, and the right column is 380 to 420 px. The right-hand player card is pinned under the score strip and scrolls on its own, so the lineup and the card scroll separately. Later the same day (owner request): on Lineup the page itself no longer scrolls on desktop. The sidebar, score strip and title row stay fixed, and the two columns each scroll inside themselves with their scrollbars hidden.

## Trade-offs accepted
Each screen step carries a desktop layout; phones still come first.

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Design System](../Specs/Design-System.md) · [ADR-025](ADR-025-Navigation-Bottom-Tabs.md) · [ADR-098](ADR-098-P6-Player-Sheet.md) · [Decisions index](INDEX.md)
