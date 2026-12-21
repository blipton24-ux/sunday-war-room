---
title: "Lineup screen"
date: 2026-12-17
tags: [spec, p6, lineup]
---
# Lineup screen

## Purpose
Lineup answers "who should I start this week?" for one league: it leads with the call (every swap worth making), then the roster, and gets the user from the call to the change on Sleeper or ESPN and back to "You're set". No Huddle stays read-only: the change itself is made on the platform.

## Users
A manager on Sunday morning before kickoff, arriving from Home's "Fix my lineup" button wanting the full list of changes; the same manager glancing at the rows during the 1 pm and 4 pm games; and on a weekday, looking back at a finished week with the week switcher.

## Behaviour
- **Order**: title with the week switcher (the league name is not repeated, ADR-145, and the score is in the strip above), then the call, then Starters, then Bench, then the unscored-rules line. No Top performers shelf: who is having a big day belongs on Matchup.
- **The call** (when at least one swap gains 0.5 points or more): the Volt call card, one line per swap in display type, "Start **Harris**, sit ~~Allen~~ **+28.3**", with the reason under it ("Allen is on bye", or both projections), thin dividers between swaps, the total gain at the top, the win chance change ("Win chance 54% → 61%") and an **Open Sleeper** (or **Open ESPN**) button that opens the user's team on the platform.
- **Swaps under 0.5 points are not shown** (backlog U-18): a +0.05 swap such as Shakir for Coker is noise against a range of ±8 points. If only such swaps remain, the lineup counts as set.
- **Checking after the change**: when the user comes back to the app after tapping Open Sleeper, Lineup starts a league refresh by itself; the call card shows "Checking Sleeper…" until it finishes, then shows the new result ("You're set", or the swaps still to make). Only after that button; otherwise the hourly sync applies, or Refresh league in the menu (pulling down only re-reads what the app already has).
- **You're set** (no swap of 0.5 points or more): a plain row, no Volt, with a green check and one short line: "118.2 projected, 61% to win". Once games have started: "Nothing left to change. 3 starters still to play."
- **Advice under the call**: each Questionable plan (ADR-082) as a plain row: "Hockenson is questionable" and what to do about it, with an amber CLOSE tag when the choice is to start him. Shown with the call or with "You're set".
- **Starters and Bench**: the shared player row (avatar with position tag, name, team chip and game, number). Only rows that change get a verdict tag: SIT on the starter the call benches, START on the bench player it starts, CLOSE on a Questionable starter; a starter who only changes slot gets a muted "TO WR"; other rows have no tag. Beside "Starters": "proj 102.6" before kickoff, "45.5 so far" during, the total once all are final.
- **A game in progress** (backlog U-04): the row's number is points so far in bold with "proj 16.1" small under it; the game clock sits beside his opponent ("vs CHI, 3rd 4:12") with a lock icon: he can't be moved and is in no swap. Points update every 45 seconds. **Final**: his score in Volt, the projection under it, and "vs CHI, Final".
- **A finished week** (every game final): the top shows one plain row with a WON, LOST or TIED tag: "Final: you scored 152.4", "Projected 141.0, Won 152–84". Rows show final points; no call. A stored score far from what the finished rows add up to is replaced by the rows' total (backlog P-33).
- **Tapping a player** opens the shared player sheet (ADR-098), built in this step: range bar, reasons, his season, news and the "what this number means" lines (ADR-114). Its own spec: [Player sheet](Player-Sheet.md). (The first version had a last-5-games chart; the 18-week season grid replaced it, ADR-150 and ADR-152.)
- **Unscored rules** (backlog U-03): one muted line under Bench, "Not counted: 2 of your league's scoring rules", tapping it lists them. Hidden when every rule is scored.
- **Screen readers**: each swap reads "FLEX: start Tre' Harris, sit Josh Allen, gains 28.3 points."; live points are not announced on every change, only when the row is focused.

## Design
Approved 2026-12-17 ([ADR-128](../Decisions/ADR-128-P6-Lineup-Design.md); mockup `mockups/p6-lineup-final.html`, first round with three call looks in `mockups/p6-lineup.html`).

- **The call**: V1, one display-type line per swap with an outlined slot tag first ("FLEX Start Vaki, sit ~~McConkey~~ +13.3"), the reason under it, and any slot move the swap needs inside the card under it ("↳ Move Harris from FLEX to WR"). The moved starter's row carries a muted "TO WR" tag.
- **Phone, Sunday**: the call → Questionable advice → Starters → Bench → unscored line. After Open Sleeper: "Checking Sleeper…", then "You're set".
- **An empty starting spot**: a row in its slot reading "Nobody in this spot" with a dashed circle and the slot tag; nothing to open ([ADR-154](../Decisions/ADR-154-P6-Empty-Spots-And-Live-Season-Square.md)).
- **Desktop**: main column as on the phone; the right column opens on the sheet of the player the call starts (Vaki), or the first starter when set. The two columns scroll on their own under a title that stays put.

![Lineup, phone, Sunday, light](../screenshots/p6-lineup-phone-sunday-light.png)
![Lineup, phone, Sunday, dark](../screenshots/p6-lineup-phone-sunday-dark.png)
![Lineup, desktop, light](../screenshots/p6-lineup-desktop-light.png)

Other screenshots: [You're set](../screenshots/p6-lineup-phone-set-light.png), [2:40 pm live](../screenshots/p6-lineup-phone-live-light.png), [finished week](../screenshots/p6-lineup-phone-final-light.png), [player sheet](../screenshots/p6-lineup-phone-sheet-light.png), [player sheet dark](../screenshots/p6-lineup-phone-sheet-dark.png), [last 5 games](../screenshots/p6-lineup-phone-sheet-games-light.png), [last 5 games dark](../screenshots/p6-lineup-phone-sheet-games-dark.png), [desktop dark](../screenshots/p6-lineup-desktop-dark.png), [set dark](../screenshots/p6-lineup-phone-set-dark.png), [live dark](../screenshots/p6-lineup-phone-live-dark.png), [finished week dark](../screenshots/p6-lineup-phone-final-dark.png).

**Design check** (`apple-design`, measured in the browser, 2026-12-17): every text pair on the Volt card passes (reason line 6.5:1, struck name 4.7:1, button 14.1:1); fixed in the mockup: week arrows widened from 32 to 44 px, the dimmed lines while checking raised from 2.9:1 to 4.7:1, the range band given a `brand-ink` edge (Volt on the light track was 1.2:1, under the 3:1 for graphics), and a Close button on the player sheet besides swipe-down (VoiceOver). Left for the owner: the avatar position tag (8 px) and team chip (9.9 px) are under the 11 pt minimum (backlog U-24).

The first sketch, from the shape review of 2026-12-17 (kept as history: the league name has since gone):

```
PHONE (390 px)                         DESKTOP (≥ 1024 px)
┌─────────────────────────┐            ┌──────┬──────────────────────┬──────────────┐
│ score strip (shell)     │            │ side │ score strip                         │
│ Lineup      ‹ Wk 14 ›   │            │ bar  ├──────────────────────┬──────────────┤
│ league name             │            │      │ Lineup  ‹ Wk 14 ›    │ player sheet │
│ ┌─ THE CALL (Volt) ───┐ │            │      │ THE CALL             │ (top swap's  │
│ │ Start Harris, sit   │ │            │      │ advice rows          │  player, or  │
│ │ ~~Allen~~     +28.3 │ │            │      │ Starters             │  the clicked │
│ │ 54% → 61%           │ │            │      │ Bench                │  one)        │
│ │ [ Open Sleeper ]    │ │            │      │ unscored line        │              │
│ └─────────────────────┘ │            └──────┴──────────────────────┴──────────────┘
│ CLOSE Hockenson Q 70%…  │
│ Starters (rows)         │
│ Bench (rows)            │
│ Not counted: 2 rules ›  │
│ tabs                    │
└─────────────────────────┘
```

- **Desktop**: main column as on the phone; the right column (ADR-104) opens on the player sheet of the player the call starts (the top starter when set); clicking a row switches it.
- **States**: loading, error, offline and "isn't here yet" from the shared parts (ADR-099, ADR-115); no opponent: the win chance is left out.

## Edge cases
- A swap whose starter's game has started: never suggested (locked players stay put, `app/model/lineup.py`).
- A Questionable starter with no bench player still unlocked at his status time (jammed): the advice row says the choice is made now and why (ADR-082).
- A starter on bye or Out: a large gain, shown in the call like any swap.
- The refresh after Open Sleeper fails: the call stays as it was with the shared "Couldn't update" banner and Retry.
- The platform link can't be built (missing team id): the button is left out; with no win chance to show either, the card says "Make the change in your fantasy app".
- A league needing reconnect (expired ESPN cookies): the shared Reconnect state instead of the call.
- IR and taxi players: listed under Bench with their own slot tag, never in swaps.

## Status
- **Shaped and decided** 2026-12-17 (15 owner decisions, ADR-123 to ADR-127). **Designed** 2026-12-17 (ADR-128).
- **Built** 2026-12-17. The 0.5-point cutoff lives in the lineup model (`MIN_SWAP_GAIN` in `api/app/model/lineup.py`), so Home and Lineup always agree; the call's logic is in `web/src/lib/lineup-call.ts`. The reason under a call line comes from data the lineup already has (out, bye, doubtful, else both projections; backlog U-25).
- **Shipped** 2026-12-19 (PR #5, then #4 into `main`), after `/qa` found and fixed six issues.
- **Changed since:** live points come from the platform's matchup rows and update every 45 seconds (2026-12-20, V-69); empty starting spots are shown, in one slot order for every league ([ADR-154](../Decisions/ADR-154-P6-Empty-Spots-And-Live-Season-Square.md)); the calls shown before kickoff are saved in `lineup_snapshots`, to be graded on Accuracy (open PR #12, [ADR-156](../Decisions/ADR-156-P6-Lineup-Calls-Replayed-Then-Saved.md), V-70).
- **Not yet seen on a real phone or a live week:** V-54 to V-57, V-69 ([Verification Gaps](../Build-Plan/Verification-Gaps.md)).

Related: [ADR-128](../Decisions/ADR-128-P6-Lineup-Design.md) · [ADR-123](../Decisions/ADR-123-P6-Lineup-Leads-With-The-Call.md) · [ADR-124](../Decisions/ADR-124-P6-Lineup-Open-The-Platform-And-Check-Back.md) · [ADR-125](../Decisions/ADR-125-P6-Lineup-Rows-Live-Points-And-Tags.md) · [ADR-126](../Decisions/ADR-126-P6-Swaps-Under-Half-A-Point-Hidden.md) · [ADR-127](../Decisions/ADR-127-P6-Player-Sheet-Built-With-Lineup.md) · [Home screen](Home-Screen.md) · [UI Screens](UI-Screens.md) · [Design System](Design-System.md) · [ADR-082](../Decisions/ADR-082-P4-Start-Sit-With-Chance-And-Lock-Timing.md) · [ADR-098](../Decisions/ADR-098-P6-Player-Sheet.md) · [ADR-104](../Decisions/ADR-104-P6-Desktop-Layout-Sidebar-And-Two-Columns.md) · [ADR-114](../Decisions/ADR-114-P6-Number-Sheet-Short-And-Plain.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
