---
# gstack: design-md-format=spec
name: No Huddle
description: A play-call wristband for fantasy managers — matte laminate and graphite, one electric Volt signal, the call as the loudest thing on screen.
colors:
  brand: "#C8F031"
  on-brand: "#12140F"
  brand-ink: "#4F6A00"
  background: "#EEF0EA"
  surface: "#FFFFFF"
  raised: "#F6F7F3"
  line: "#D8DCD3"
  text: "#12140F"
  text-muted: "#5B6157"
  success: "#0B7A3E"
  error: "#C2261B"
  warning: "#A15C00"
  dark-brand: "#C8F031"
  dark-on-brand: "#12140F"
  dark-brand-ink: "#C8F031"
  dark-background: "#101210"
  dark-surface: "#1B1E1A"
  dark-raised: "#252923"
  dark-line: "#33382F"
  dark-text: "#EEF1EA"
  dark-text-muted: "#9AA196"
  dark-success: "#4CD486"
  dark-error: "#FF7A6B"
  dark-warning: "#F2B445"
  pos-qb: "#FB7185"
  pos-rb: "#34D399"
  pos-wr: "#60A5FA"
  pos-te: "#FBBF24"
  pos-flex: "#A3E635"
  pos-k: "#C084FC"
  pos-dst: "#22D3EE"
glass:
  tint: "rgb(255 255 255 / 0.72)"
  edge: "rgb(18 20 15 / 0.14)"
  shine: "rgb(255 255 255 / 0.9)"
  dark-tint: "rgb(27 30 26 / 0.76)"
  dark-edge: "rgb(255 255 255 / 0.14)"
  dark-shine: "rgb(255 255 255 / 0.16)"
  blur: 20px
  saturate: 1.8
typography:
  display:
    fontFamily: Schibsted Grotesk
    fontWeight: 800
    fontSize: 1.5rem
    letterSpacing: -0.01em
  score:
    fontFamily: Schibsted Grotesk
    fontWeight: 900
    fontSize: 2rem
    letterSpacing: -0.02em
  verdict:
    fontFamily: Schibsted Grotesk
    fontWeight: 800
    fontSize: 0.75rem
    letterSpacing: 0.02em
  body:
    fontFamily: Source Sans 3
    fontWeight: 400
    fontSize: 1rem
    lineHeight: 1.45
  label:
    fontFamily: Source Sans 3
    fontWeight: 700
    fontSize: 0.84rem
    letterSpacing: 0em
  number:
    fontFamily: Source Sans 3
    fontWeight: 700
    fontFeature: tnum
rounded:
  sm: 4px
  md: 6px
  lg: 10px
  sheet: 16px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  2xl: 32px
  tap: 44px
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    rounded: "{rounded.md}"
    height: 46px
  button-secondary:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.line}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
  call-card:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    rounded: "{rounded.lg}"
  live-tag:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    rounded: "{rounded.sm}"
  verdict-tag:
    borderColor: currentColor
    rounded: "{rounded.sm}"
  input:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.line}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
  tab-active:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.on-brand}"
    rounded: 27px
---

# No Huddle

## Overview

**Creative North Star:** the quarterback's play-call wristband: a matte, printed card read in one glance under pressure. The call is the biggest thing on screen; Volt marks what is ours and what to do next.
**Product context:** a read-only fantasy football assistant (Sleeper, ESPN; Yahoo later): start/sit calls with ranges and reasons, win odds, waivers, trades, live game day, rankings, accuracy. Peers: Sleeper, FantasyPros, ESPN Fantasy, Underdog, theScore.
**Mode per surface:** every screen is Operate (finish a task). Sign-in and onboarding lean slightly Persuade but keep the same system.
**Reference sites:** sleeper.com, fantasypros.com, espn.com/fantasy/football, underdogfantasy.com, thescore.com (researched 2026-12-17: dark navy or black with one bright accent, condensed italic display, card feeds).
**Key characteristics:**
- The call reads first: "Start Shakir, sit Coker" in display type on the Volt call card.
- One electric brand color, used sparingly; everything else neutral.
- Matte surfaces, small corners, no glow, no gradients. One exception: the phone's tab bar is glass (ADR-172).
- Numbers line up (tabular figures) and never jump during live updates.
- Light and dark are equals; the theme follows the phone.

## Colors

**Strategy:** Restrained. One brand color (Volt) plus neutrals and three status colors; color always carries meaning.
**Light or dark:** both. Managers decide on a couch in the morning, glance in a sunny stadium in the afternoon and check at night, so the app follows the phone's setting ([ADR-101](docs/Decisions/ADR-101-P6-Theme-Follows-The-Phone.md)). Light is "laminate" (cool grey ground, white surfaces); dark is "graphite" (warm near-black, never navy).

- **Volt (`brand`)** appears only on: the logo mark, the call card, primary buttons, the LIVE tag, the win-chance bar, the range band in the player sheet, and behind the selected tab of the phone's bar. Text on Volt is always `on-brand` (14:1).
- **`brand-ink`** is Volt's readable form for text and thin lines on light backgrounds (olive, 5.4:1 on the ground); in dark, Volt itself is readable (14:1), so `dark-brand-ink` is Volt.
- **Status:** `success` = START / good / gains, `error` = SIT / bad, `warning` = CLOSE / caution. Each always comes with its word or an arrow, never color alone.
- **Position colors** are fixed across the app and only appear as small slot tags.
- Dark surfaces step up in lightness (`dark-background` → `dark-surface` → `dark-raised`) to show depth instead of inverting light-mode shadows.

Every text pairing passes WCAG AA in both themes (checked 2026-12-17: muted text 5.6:1 light, 7.1:1 dark; status colors 4.5:1 or better on their grounds).

## Typography

- **Schibsted Grotesk** (Google Fonts, OFL; 400-900): display voice for screen titles, scores, the call and the START / SIT / CLOSE verdict words. Upright, never italic, never condensed: a calm decision rather than broadcast hype.
- **Source Sans 3** (Google Fonts, OFL; 200-900): body, labels, buttons and every number, with `font-variant-numeric: tabular-nums` wherever digits align.
- Loaded with `next/font/google` (self-hosted at build, no runtime request to Google).
- Scale: score 2rem / title 1.5rem / call 1.3rem / body 1rem / small 0.84rem / tag 0.7rem. Levels differ by size and weight, not weight alone.
- Labels are sentence case at 0.84rem bold; no tiny tracked all-caps labels.

## Layout

- **Phone (≤ 640 px):** one column, 14-16 px side padding. Top: a slim score strip on every screen (logo tile, "You" and opponent scores with small labels, LIVE or PROJ tag, win chance, 5 px Volt win bar). Then the page title with the week switcher on its right and the league name under it (Home shows the title alone and always the current week, [ADR-121](docs/Decisions/ADR-121-P6-Home-Design.md)); content; a floating glass bar of tabs, Home, Lineup, Matchup and More ([ADR-172](docs/Decisions/ADR-172-P5-Floating-Glass-Tab-Bar-And-Ask-Button.md), [ADR-112](docs/Decisions/ADR-112-P6-App-Shell-Score-Strip.md), [ADR-097](docs/Decisions/ADR-097-P6-Chat-Tab-Hidden-Until-P5.md)); More opens a sheet ([ADR-166](docs/Decisions/ADR-166-P6-Phone-More-Sheet.md)). Designed at 390 × 844 points.
- **Desktop (≥ 1024 px):** left sidebar (logo, the football screens, and at the bottom the league button, whose menu holds Settings and refresh, [ADR-117](docs/Decisions/ADR-117-P6-Settings-In-League-Menu.md); Sign out is in Settings only, [ADR-163](docs/Decisions/ADR-163-P6-Sign-Out-Only-In-Settings.md)), the same score strip across the top of the main area, main column fills the space, a 380-420 px right column for the player sheet and secondary context that scrolls on its own; max width 1600 px, 32 px side padding ([ADR-104](docs/Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md)).
- **Density:** compact; 4 px base. Rows are 52-60 px tall with a 1 px `line` divider. Lists are plain rows under section headings; cards only for things you act on ([ADR-102](docs/Decisions/ADR-102-P6-Cards-Only-For-Things-You-Act-On.md)).
- Every tap target is at least 44 px. Safe-area padding top and bottom.

## Elevation & Depth

- Separation comes from surface steps and 1 px lines, not shadows.
- The player sheet and menus use one shadow: `0 8px 24px rgba(0,0,0,.18)` (offset plus blur), with a 45% black scrim behind the sheet.
- No glows, no gradients, and no frosted glass except the phone's tab bar (below).

### Glass: the phone's tab bar only (ADR-172)

- **Where:** the floating tab bar under 1024 px (and the Ask button beside it, when it arrives). Cards, headers, sheets, banners, menus and the desktop sidebar stay flat.
- **Values:** the `glass` tokens above: tint, then `blur(20px) saturate(1.8)` (with `-webkit-`), the player sheet's one shadow, a 1 px inset `edge` and a 1 px `shine` along the top. The tint is heavier than Apple's so labels pass AA over white and black alike.
- **Size:** pill 62 px tall, 31 px corners, 4 px inside, at most 19rem wide and centered, at least 8 px from the sides; 12 px above the bottom, or 12 px into the home bar's safe area. Pages end with `--dock-clear` of space so the last row scrolls above it; it is sized for the largest safe-area inset, so a browser bar sliding away on Android moves the pill and not the page.
- **Large text** (the bar's width under 12rem, about 175% text on a phone): the labels are never capped. Columns size to their labels, the pill grows taller (22 px corners, tabs 14 px), and Volt paints the selected tab itself without sliding. Spacing inside the bar is in px so it doesn't grow with the text.
- **Selected tab:** Volt behind the whole 54 px tab (27 px corners, a 1 px `brand-ink` ring), `on-brand` icon (22 px) and label; it slides in 260 ms ease-in-out. Unselected: `text-mid`, `#3a3f36` light and `#c9cec4` dark. The focus ring sits inside the tab, in `text` (`on-brand` on the selected one).
- **Solid fallback** (`surface`, no blur): when the browser cannot blur, and under reduced transparency or more contrast. In forced colors: system colors, a border, and `Highlight` behind the selected tab. Under reduced motion nothing slides.
- **Press:** on this bar only, the pressed icon shrinks to 86% (120 ms, not under reduced motion). Everywhere else pressed is darker, with no shrinking.
- **Picking a screen in More:** More stays selected until that screen shows, so the mark never goes back and forth. If it never does, the mark returns to the real screen after 20 seconds, or sooner when More is tapped or the page is shown again.

## Shapes

- `sm` 4 px: tags (verdict, LIVE, position). `md` 6 px: buttons, inputs, toggles. `lg` 10 px: the call card and scoreboard. `sheet` 16 px: top corners of the player sheet. `full`: avatars only.
- No pill buttons (the tab bar is the one pill-shaped thing, ADR-172). Nested elements use the outer radius minus the gap.

## Components

- **Logo:** two heavy arrowheads leaning forward 14°, ink on a Volt tile (`design/logo/no-huddle-icon.svg`); the mark alone in ink on light grounds and Volt on dark (`no-huddle-mark-ink.svg`, `no-huddle-mark-volt.svg`). In the header: the 28 px tile, then "No Huddle" upright in Schibsted Grotesk 800. Never italicise the wordmark, recolour the mark or put it on a tile of another color ([ADR-111](docs/Decisions/ADR-111-P6-Logo-Leaning-Arrowheads.md)).

- **Primary button:** Volt fill, `on-brand` text, 46 px tall. Pressed: 6% darker; focus-visible: 2 px `text` ring with 2 px offset; disabled: `raised` fill, `text-muted` text.
- **Secondary button:** `surface` fill, 1.5 px `line` border.
- **Call card:** Volt fill; "The call" label, the call in display type (dropped player struck through), gain and win-chance change in tabular numbers.
- **Verdict tag:** 1.5 px border and text in the status color, the word always present (START / SIT / CLOSE).
- **Player sheet card:** the top of the player sheet is filled with the player's NFL team color (white text, his position rank large and faint behind his name); the only place team color fills more than a chip ([ADR-150](docs/Decisions/ADR-150-P6-Player-Sheet-Design.md)). Matchup tiles in the sheet use `success`, `warning` and `error` tints with the words Easy, Fair and Tough.
- **Team chip:** the NFL team's three-letter code, white 0.62rem Schibsted Grotesk 800 on the team's main color (or darker secondary if white text would fall below 4.5:1), 3-4 px corners; no NFL logos ([ADR-113](docs/Decisions/ADR-113-P6-Team-Color-Chips.md)).
- **"What this number means" sheet:** short labelled lines: Projection, Range ("8 times in 10, he lands in this range"), Why, Frozen at kickoff ([ADR-114](docs/Decisions/ADR-114-P6-Number-Sheet-Short-And-Plain.md)).
- **Banners:** surface fill with a 4 px left edge (SIT red for errors, CLOSE amber for offline, muted for "As of"), the message, and Retry or Reconnect on the right ([ADR-115](docs/Decisions/ADR-115-P6-Shared-Parts-And-States.md)).
- **Player row:** avatar (headshot or initials) with position tag bottom-left, name, team chip and game, projection, verdict tag. Tap opens the player sheet ([ADR-098](docs/Decisions/ADR-098-P6-Player-Sheet.md)).
- **Home gauges:** three half-circle dials (Lineup, Strength, Playoffs) on one surface card under a league label; number in score type, name in display 0.82rem, one muted caption; the Lineup arc is `warning` while swaps are due and `success` when set, the others `text`; the Playoffs dial has a `text` tick at the playoff cut ([ADR-121](docs/Decisions/ADR-121-P6-Home-Design.md)). **Odds dial** ([ADR-179](docs/Decisions/ADR-179-P5-Home-Shows-The-Odds-In-The-Third-Dial.md)): the third dial shows the odds where the record was, with the record in the caption; its name is "Playoff odds", then "Title odds" with a small trophy in the playoffs. Arc and number in `text`, no new color; before the season the arc is dashed; "over 99%" and "under 1%" put the small word over the number; a team that is out reads "Out". The tick at the playoff cut stays only where there are no odds (an unsupported league).
- **Range bar:** `raised` track, Volt band from bust to boom, a `text`-colored tick at the projection, with the three numbers labelled.
- **Inputs:** `surface` fill, `line` border, `text` color for typed text, placeholder and autofill set explicitly in both themes (U-14).
- **Accuracy posters (the one exception):** on the Accuracy screen only, four posters filled with the position colors (RB green, WR blue, Volt, K purple), `#12140F` ink text in both themes, a faint oversized logo arrow behind the words, huge proportional numbers in Schibsted Grotesk 900, 10 px corners ([ADR-160](docs/Decisions/ADR-160-P6-Accuracy-Poster-Wall.md)).
- **More sheet (phone):** a card with the current league and Refresh; tapping the league opens up to three recent ones, then All leagues with search; big buttons for Rankings, Waivers, Trades and Accuracy, Settings across the width, then Connect a league. Changing league closes only the league list ([ADR-166](docs/Decisions/ADR-166-P6-Phone-More-Sheet.md)).
- **Settings:** on desktop the selected league or platform is docked in the right column, with no slide-in; the app card has the logo and a Volt Install button, plain while ESPN needs reconnecting ([ADR-165](docs/Decisions/ADR-165-P6-Settings-Look-Docked-Panel.md)).
- **Confirm boxes:** a short question, one short line, Cancel and one word (ADR-165).
- **States:** loading as content-shaped grey blocks, empty as one sentence and one action, error as what failed with Retry while keeping the last data, stale as "as of 10:42" ([ADR-099](docs/Decisions/ADR-099-P6-Shared-Screen-States.md)).

## Do's and Don'ts

- Do keep Volt to the listed places; if a new element wants Volt, it must be the one action or the "ours" signal on that screen.
- Do put text on Volt in `on-brand` only, and use `brand-ink` for Volt-colored text on light grounds.
- Do pair every status color with its word or an arrow.
- Do use tabular numbers for every score, projection and percentage, except the big scoreboard score, which uses proportional figures so the decimal point doesn't open a gap ([ADR-116](docs/Decisions/ADR-116-P6-Big-Scores-Proportional-Figures.md)).
- Don't use navy, gradients, glows, italic or condensed display type, or pill buttons.
- Don't put glass on anything but the phone's tab bar (ADR-172).
- Don't box lists in cards, nest cards, or add icons in colored circles.
- Don't use Volt for "good": good is `success` green; Volt means brand and action.
- Don't join words with middle dots or bullets ("RB · DAL · 14.1 pts/wk"): they read as machine-made. Write a short sentence or use a comma ("RB, Dallas. Drop Allgeier."), or give each fact its own labelled column ([ADR-142](docs/Decisions/ADR-142-P6-No-Middle-Dots.md)).
- Don't put plain numbers in outlined pill tags; tags are for status words (START, Q, LIVE). Numbers go in labelled columns.

## Motion

- **Approach:** minimal-functional.
- **Easing:** ease-out `cubic-bezier(0.16, 1, 0.3, 1)` to enter and exit, ease-in-out `cubic-bezier(0.65, 0, 0.35, 1)` to move, `linear` if constant; never ease-in on UI.
- **Duration:** press and hover 100-150 ms; controls and menus 150-250 ms; the player sheet 300 ms.
- **The one authored moment:** when lineup advice loads, the verdict words settle in (opacity and 2 px rise, 150 ms, staggered 30 ms).
- **The Accuracy entrance (ADR-160):** on that screen only, the big numbers pop (500 ms), the call stamps land one by one (280 ms, 70 ms apart), the position bars grow (600 ms) and the background arrows drive in (900 ms), all ease-out.
- Everything is off under `prefers-reduced-motion` ([ADR-105](docs/Decisions/ADR-105-P6-Accessibility-Basics.md)). No pulsing dots: LIVE is a static tag.

## Decisions Log
| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-12-17 | Initial design system created | /design-consultation after research on five fantasy and sports apps; owner chose Volt over Blitz orange after comparing five screens in both themes (ADR-107 to ADR-110) |
| 2026-12-17 | Logo: leaning arrowheads on Volt (3c) | Owner chose after five rounds; clearest at 16 px, the lean reads as speed (ADR-111) |
| 2026-12-17 | App shell: V1 with a slim score strip | Owner picked from four directions; app stays read-only, so no docked swap bar (ADR-112) |
| 2026-12-17 | Team color chips; short number sheet; shared parts approved for now | Owner decisions (ADR-113, ADR-114, ADR-115); sheet in `mockups/p6-shared-parts.html` |
| 2026-12-17 | Big scoreboard score in proportional figures | Owner decision (ADR-116): tabular figures put a digit-wide gap around the decimal point |
| 2026-12-17 | Settings moved into the league menu on desktop | Owner decision (ADR-117): account and app options together, like a desktop account menu |
| 2026-12-17 | Home: gauges, ordered to-do list, no week switcher | Owner decision after three mockup rounds (ADR-118 to ADR-121) |
| 2026-12-18 | Desktop uses the window: max width 1280 to 1600 px, flexible main column, right column scrolls on its own | Owner request: the content left huge margins on a large monitor (ADR-104 updated) |
| 2026-12-18 | Waivers: Volt call card with number columns, player sheet on the desktop right | Owner decision after three mockup rounds (ADR-140 to ADR-143) |
| 2026-12-18 | No middle dots between words; numbers in labelled columns, not pill tags | Owner decision (ADR-142): dot-joined facts and pill tags read as machine-made |
| 2026-12-20 | Rankings: Volt edge on your players (olive line beside it in light), position tag with his position rank, tier headers that pin | Owner decision after four mockup rounds (ADR-151) |
| 2026-12-20 | Player sheet: team-color card, season grid, Easy/Fair/Tough tiles | Owner decision after two mockup rounds (ADR-150) |
| 2026-12-17 | Active-tab line and Volt text on light use `brand-ink` | Volt itself is 2.6:1 on the light ground, below the 3:1 non-text minimum |
| 2026-12-21 | Accuracy: a wall of colored posters with its own entrance motion, the one exception to the calm rules | Owner decision after three mockup rounds: a season in review should look like one (ADR-160) |
| 2026-12-24 | Settings: docked panel in the app's cards, short confirm boxes; Sign out only in Settings | Owner decision after three mockup rounds (ADR-163, ADR-165) |
| 2026-12-24 | Phone More menu: grouped sheet, recent leagues then All leagues, big buttons | Owner decision after two rounds, against the recommended options (ADR-166) |
| 2026-12-28 | Phone tab bar floats as a glass pill; glass nowhere else | Owner choice (ADR-172, direction A in `mockups/p5-tab-bar.html`): look current while numbers stay on flat surfaces |
| 2026-12-29 | Home's third dial shows the odds, record beneath; a trophy marks title odds. | Owner choice (ADR-179): simplest of three, matches the dials, keeps lineup fixes near the top |
