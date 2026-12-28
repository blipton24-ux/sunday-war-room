---
title: "Design System"
date: 2026-12-17
tags: [spec, ui, design]
---
# Design System

## Purpose
The app's brand and the shared look every screen is built from: name, logo, colors, type, spacing, layout and shared parts. P6 starts it fresh ([P6 Build Plan](../Build-Plan/P6-Build-Plan.md) step 1), replacing the Sunday War Room name and look.

## Users
A fantasy manager on a phone, often one-handed: Sunday morning deciding who to start, during games checking scores, midweek on waivers and trades. Desktop is secondary.

## Behaviour
What step 1 settled, in order. All of it is decided and built.

1. **Name: No Huddle** ([ADR-106](../Decisions/ADR-106-P6-Name-No-Huddle.md)): used in the header, sign-in, install name, page titles and the store app later. The repo folder stays `FFCC/`.
2. **Colors and type** (decided): Volt brand color, laminate and graphite neutrals, Schibsted Grotesk and Source Sans 3, small corners, compact spacing, minimal motion. Exact values in `DESIGN.md` (repo root) ([ADR-107](../Decisions/ADR-107-P6-Brand-Color-Volt.md) to [ADR-110](../Decisions/ADR-110-P6-Shapes-Spacing-And-Motion.md)).
3. **Logo** (decided): two heavy arrowheads leaning forward 14°, ink on a Volt tile, with the upright name beside it in the header; SVG masters in `design/logo/` ([ADR-111](../Decisions/ADR-111-P6-Logo-Leaning-Arrowheads.md)).
4. **Layout and shared parts** (decided): a slim score strip on top of every screen ([ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md)); NFL teams as color chips ([ADR-113](../Decisions/ADR-113-P6-Team-Color-Chips.md)); the "what this number means" sheet in short labelled lines ([ADR-114](../Decisions/ADR-114-P6-Number-Sheet-Short-And-Plain.md)); buttons, inputs, loading, empty, error, stale, offline, the unscored-rules note and the league switcher ([ADR-115](../Decisions/ADR-115-P6-Shared-Parts-And-States.md)), approved for now and open to change in screen loops.
5. **Writing** (added by the Waivers loop): no middle dots between words; sentences, commas or labelled columns ([ADR-142](../Decisions/ADR-142-P6-No-Middle-Dots.md)). Big scores use proportional figures, every other number tabular ones ([ADR-116](../Decisions/ADR-116-P6-Big-Scores-Proportional-Figures.md)).

Settled in the design review (2026-12-17):
- **Header (phone):** the score strip, nothing else. Pulling down re-reads the latest saved numbers; the theme setting is in Settings; the league switcher is in More ([ADR-096](../Decisions/ADR-096-P6-Slim-Phone-Header.md), amended by [ADR-112](../Decisions/ADR-112-P6-App-Shell-Score-Strip.md); the league name left the page titles in [ADR-145](../Decisions/ADR-145-P6-Polish-After-The-First-Screens.md)).
- **Bottom tabs:** Home · Lineup · Matchup · More as built in P6 ([ADR-097](../Decisions/ADR-097-P6-Chat-Tab-Hidden-Until-P5.md)). Decided for P5, 2026-12-28: there is no Chat tab; Strategy joins the bar when its screen works ([ADR-169](../Decisions/ADR-169-P5-Five-Button-Bar-And-Moves-In-More.md)).
- **Floating glass bar** (decided 2026-12-28; reviewed, tested and merged the same day, not deployed, not yet seen on a real iPhone, [ADR-172](../Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md)): on the phone the tabs sit in a floating glass pill, with Ask as a separate round glass button to its right once it works. Volt in the bar means "you are here", so Ask is not Volt. Glass is for the bar and Ask only; cards, headers and sheets stay flat. Solid fallback without blur support, or with reduced transparency or more contrast.
- **Tapping a player** opens one **player sheet** over the current screen (projection, range, reasons, season, usage, news), pulled up to full height, swiped down to return ([ADR-098](../Decisions/ADR-098-P6-Player-Sheet.md)).
- **Five shared states** ([ADR-099](../Decisions/ADR-099-P6-Shared-Screen-States.md)): loading as grey shapes laid out like the content; empty as one sentence and one action; error as what failed and Retry, keeping the last data; stale as "as of 10:42"; each section loads on its own.
- **Offline** ([ADR-100](../Decisions/ADR-100-P6-Offline-Keeps-Data-While-Open.md)): losing signal while the app is open keeps the last numbers with the "as of" line; nothing is stored on the phone.
- **Theme** follows the phone's light or dark setting, with an override in Settings ([ADR-101](../Decisions/ADR-101-P6-Theme-Follows-The-Phone.md)). Both themes are designed together.
- **Cards** only for something you act on or that stands alone (scoreboard, a swap, a trade idea); lists are plain rows under section headings ([ADR-102](../Decisions/ADR-102-P6-Cards-Only-For-Things-You-Act-On.md)).
- **Tokens** live in `DESIGN.md` (repo root), explained here; the web app's tokens match it ([ADR-103](../Decisions/ADR-103-P6-DESIGN-md-Holds-The-Tokens.md)).
- **Desktop**: a left sidebar, two columns where they help, the player sheet as a right-hand panel ([ADR-104](../Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)).
- **Accessibility basics** ([ADR-105](../Decisions/ADR-105-P6-Accessibility-Basics.md)): visible focus rings, live scores announced politely, no animation under reduce-motion, layouts that work at 200% text zoom, nothing shown by color alone.
- **Brief for 1b:** the new look must not be one of the three looks AI tools default to (cream with a serif; near-black with one neon or gold accent; newspaper hairlines with an italic serif). The P1 look, near-black with bronze, sat close to the second.

Fixed by earlier decisions unless the owner reopens them: bottom tabs and More on phones ([ADR-025](../Decisions/ADR-025-Navigation-Bottom-Tabs.md)), phone-first with tap targets of at least 44 px and nothing that needs hover ([ADR-095](../Decisions/ADR-095-P6-UI-Before-P5.md)), player headshots with an initials fallback ([ADR-037](../Decisions/ADR-037-Headshots-Next-Image-Cache.md)).

## Design
The values live in `DESIGN.md` (repo root) (ADR-103). Previews: `mockups/p6-volt-vs-orange.html` (five screens, Volt or Blitz orange, light or dark) and `mockups/p6-brand-colors.html` (every candidate color on one screen).

![Volt, light](../screenshots/p6-brand-volt-light.png)

![Volt, dark](../screenshots/p6-brand-volt-dark.png)

![Logo, final comparison](../screenshots/p6-logo-final.png)

![App shell, light](../screenshots/p6-shell-light.png)

![App shell, dark](../screenshots/p6-shell-dark.png)

![Shared parts, light](../screenshots/p6-shared-parts-light.png)

All shared parts: `mockups/p6-shared-parts.html`. The design in use on real screens: [Home](Home-Screen.md), [Lineup](Lineup-Screen.md), [Matchup](Matchup-Screen.md), [Waivers](Waivers-Screen.md), [Rankings](Rankings-Screen.md), [Player sheet](Player-Sheet.md).

## Edge cases
- Long league and team names in the header at 360 px.
- Typed text, placeholders and browser autofill in inputs, in both themes (U-14).
- A player with no photo, a defense, a missing team (U-15, U-16).
- Offline: what a screen shows with no connection (U-11).

## Status
Step 1 shaped, designed and built 2026-12-17 (ADR-096 to ADR-117), merged into `main` 2026-12-19 (PR #4). Six screens and the player sheet have been built on it since (Accuracy merged 2026-12-22); Trades, Settings, sign-in and onboarding have its colors and shell but still their old layouts ([UI Screens](UI-Screens.md)). Known leftovers: tiny text on the position tag and team chip (backlog U-24), a few buttons that don't match yet (U-23).

Related: [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [UI Screens](UI-Screens.md) · [ADR-032](../Decisions/ADR-032-Visual-Sunday-War-Room-Style.md) · [ADR-033](../Decisions/ADR-033-Name-Sunday-War-Room.md) · [ADR-024](../Decisions/ADR-024-Theme-Dark-First.md) · [ADR-025](../Decisions/ADR-025-Navigation-Bottom-Tabs.md) · [ADR-041](../Decisions/ADR-041-Accessibility-Standard.md)
