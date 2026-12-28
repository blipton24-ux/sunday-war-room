---
title: "Settings screen"
date: 2026-12-24
tags: [spec, p6, settings]
---
# Settings screen

## Purpose
Settings is where a manager changes which leagues and platform logins the app uses, how the app looks, and ends or deletes the account. Every control works and says that it did.

## Users
A manager on a phone or desktop doing an occasional chore: unfollow a league, reconnect ESPN, switch the theme, sign out. Visits are rare, so the page is short.

## Behaviour

### The page
One page in this order ([ADR-161](../Decisions/ADR-161-P6-Settings-One-Page-Leagues-First.md)): **Leagues**, **Connections**, **Appearance and app**, **Account**. The owner's model preview switch also lives here (see below); where it sits is settled in Design.

### Leagues
- One row per followed league: the league's name, your team (or the ESPN warning, or "Choose your team"), the platform, when it last synced ([ADR-162](../Decisions/ADR-162-P6-Settings-League-Row-And-Panel.md)).
- One **Add leagues** row under them, for either platform ([ADR-165](../Decisions/ADR-165-P6-Settings-Look-Docked-Panel.md)).
- Choosing a row shows that league: in a sheet on a phone, in the right column on desktop. It has:
  - **My team** picker. Saving shows "Team saved"; a failed save shows a message.
  - **Refresh league**, for that league, whichever league the other screens are showing. Messages as in the league menu: "Syncing in the background…", then "League updated" or "Sync failed. Try again in a minute." A paused league offers Reconnect or Connect ESPN instead.
  - **Unfollow**, with a confirmation. Success shows "League removed"; failure shows "Couldn't remove the league. Try again." Unfollowing the last league sends you to onboarding.

### Connections
One row per platform.
- **Sleeper:** the username, or "Not connected" with Connect. There is no Disconnect: nothing secret is stored, and Add leagues accepts another username.
- **ESPN**, one of:

| State | Row shows | Actions |
|---|---|---|
| Not connected | "Not connected" | Connect, on the row |
| Connected | "Connected" | The row opens: Update cookies, Disconnect |
| Sign-in expired (ESPN refused the cookies) | The expired warning, and a banner | Reconnect, on the banner and in the opened row |
| Disconnected on purpose ([ADR-164](../Decisions/ADR-164-P6-ESPN-Disconnected-State.md)) | "Disconnected" | Connect, on the row |

- **Disconnect** asks first, deletes the stored cookies and shows "ESPN disconnected"; failure shows "Couldn't disconnect. Try again." Leagues that used that login stay followed, pause, and say why. No expired banner appears. Reconnecting clears the state.
- With no followed league using the login, disconnecting removes the account and ESPN reads "Not connected", as today.

### Appearance and app
- **Theme:** Match device (read aloud as "Match my device"), Light or Dark ([ADR-101](../Decisions/ADR-101-P6-Theme-Follows-The-Phone.md)).
- **App card:** the logo, "No Huddle app" and a Volt **Install** button, or "Show steps" where the browser cannot install; plain instead of Volt while ESPN needs reconnecting. On iPhone, a sheet shows three steps: tap Share in Safari, choose Add to Home Screen, tap Add. Once installed, one "App installed" line.

### Model preview (owner only)
A section between the app card and Account, shown only while a model is in preview ([ADR-081](../Decisions/ADR-081-P4-Going-Live-In-Shadow-Mode.md)). With none, there is no section. A failed switch shows a message.

### Account
- The name and email, not editable.
- **Sign out.** The only Sign out in the app ([ADR-163](../Decisions/ADR-163-P6-Sign-Out-Only-In-Settings.md)). A failure shows a message.
- **Delete account**, with a confirmation. It shows progress while deleting, then goes to sign-in; failure shows "Couldn't delete the account. Try again."

### Confirm boxes
Each has Cancel and one word ([ADR-165](../Decisions/ADR-165-P6-Settings-Look-Docked-Panel.md)):

| Title | Line under it | Button |
|---|---|---|
| Disconnect ESPN? | Leagues using this sign-in will pause. | Disconnect |
| Unfollow {league}? | You can add it back anytime. | Unfollow |
| Delete your account? | This can't be undone. | Delete |

### The league menu
On the phone, More is a sheet: [UI Screens](UI-Screens.md) describes it ([ADR-166](../Decisions/ADR-166-P6-Phone-More-Sheet.md)). The desktop league menu keeps the leagues, "Connect a league", "Refresh league" and Settings ([ADR-117](../Decisions/ADR-117-P6-Settings-In-League-Menu.md)). Sign out leaves both ([ADR-163](../Decisions/ADR-163-P6-Sign-Out-Only-In-Settings.md)).

### States
The shared ones ([ADR-099](../Decisions/ADR-099-P6-Shared-Screen-States.md), [ADR-115](../Decisions/ADR-115-P6-Shared-Parts-And-States.md)):

| State | What happens |
|---|---|
| Loading | A skeleton while the account and leagues load; the team picker says it is loading teams |
| Empty | No leagues never reaches this page (see Edge cases) |
| Error | A failed account, league or team load shows an error with Retry, never "Not connected" or an empty list |
| Offline | The shared offline banner; data already loaded stays on screen while the app is open ([ADR-100](../Decisions/ADR-100-P6-Offline-Keeps-Data-While-Open.md)) |
| Saving | The control being saved is busy until the answer comes back |
| Failure | Every save that fails says so |

### Fixes included
Found by reading the code on 2026-12-24, **not yet reproduced**. Each gets a failing test first where practical.
- A failed account, league or team load has no error, retry or offline state; a failed account load reads as "Not connected".
- A failed team change, preview switch or sign out says nothing; delete needs visible progress.
- A deliberate ESPN disconnect reads as "Sign-in expired" (ADR-164).
- Tap targets under 44 px; the theme picker has no arrow keys; heading order; contrast of the red confirm button in dark mode.
- "War room" wording in Settings (part of backlog P-34), the grey Sign out button (U-23) and the theme picker's mounted flag (part of P-16).

### Left out
Name or email editing, data export, notification settings, and privacy or terms links (those pages do not exist yet).

## Design
Approved by the owner 2026-12-24 after three rounds ([ADR-165](../Decisions/ADR-165-P6-Settings-Look-Docked-Panel.md); mockup `mockups/p6-settings-r3.html`, earlier rounds `p6-settings.html` and `p6-settings-r2.html`).
- **Phone:** one column in cards: Leagues, Connections, Appearance, the app card, Account.
- **Desktop** ([ADR-167](../Decisions/ADR-167-P6-Settings-Desktop-Appearance-On-The-Left.md), decided 2026-12-24; the round 3 mockup shows the earlier columns):
  - Left: Leagues, Connections, Appearance (the theme picker, then the app card).
  - Right, 380-420 px: the selected league or platform (the first league until one is chosen), Model preview when present, Account. Nothing slides in and there is no scrim.

The More menu drawn inside the round 3 mockup is older than the approved one in `mockups/p6-more-r2.html`. The visual rules are `DESIGN.md` (repo root).

## Edge cases
- **No followed leagues:** every signed-in page, Settings included, sends you to onboarding, so Sign out and Delete account cannot be reached. Left by the owner (2026-12-24) for Sign in and Onboarding, now in P8 ([ADR-168](../Decisions/ADR-168-P5-Strategy-Phase-And-P6-Closed.md)); backlog U-37.
- **A public ESPN league added by its link** uses no login, so disconnecting does not touch it. A league added through the cookie sign-in is tied to that login, public or not.
- **Disconnected with other league screens open:** they must say the league is paused because ESPN is disconnected, not that the sign-in expired.
- A long league or team name, and several leagues: the rows stay one per league.
- A league whose teams have not synced yet has no team to show or pick.
- **Following a private ESPN league after disconnecting in another tab** is refused, so it is never saved without its login ([ADR-051](../Decisions/ADR-051-ESPN-Access-Link-First-Cookie-Fallback.md); backlog P-38).

## Status
2026-12-24: shaped, decided and designed (ADR-161 to ADR-167). On branch `p6-settings`: **built, reviewed and tested** (870 API, 295 web unit and 158 browser tests passed, 1 skipped). **Merged** 2026-12-24 (PR #16), main's CI green.

Related: [ADR-161](../Decisions/ADR-161-P6-Settings-One-Page-Leagues-First.md) · [ADR-162](../Decisions/ADR-162-P6-Settings-League-Row-And-Panel.md) · [ADR-163](../Decisions/ADR-163-P6-Sign-Out-Only-In-Settings.md) · [ADR-164](../Decisions/ADR-164-P6-ESPN-Disconnected-State.md) · [ADR-165](../Decisions/ADR-165-P6-Settings-Look-Docked-Panel.md) · [ADR-166](../Decisions/ADR-166-P6-Phone-More-Sheet.md) · [ADR-167](../Decisions/ADR-167-P6-Settings-Desktop-Appearance-On-The-Left.md) · [UI Screens](UI-Screens.md) · [P6 Build Plan](../Build-Plan/P6-Build-Plan.md) · [Specs index](INDEX.md)
