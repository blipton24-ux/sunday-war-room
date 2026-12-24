/**
 * Settings and the phone's More sheet (ADR-161 to ADR-166) where they can go wrong: saves that
 * fail, a sync that outlives the screen it started from, and a sheet the page changes under.
 * Every test has its own throwaway user.
 */
import { expect, test, type Page, type Route } from "@playwright/test";

import { connectPrivateLeague, PRIVATE_NAME } from "./support/espn";
import { closeDb, db, FIXTURE_LEAGUE, newConnectedUser, signIn, uniqueEmail } from "./support/helpers";

// The service worker would answer requests before page.route sees them.
test.use({ serviceWorkers: "block" });
test.afterAll(closeDb);

const PHONE = { width: 390, height: 844 };
const moreTab = (page: Page) => page.getByRole("navigation", { name: "Main" }).getByRole("button", { name: /More/ });
const moreSheet = (page: Page) => page.getByRole("dialog", { name: "More" });
const toast = (page: Page, text: string) => page.getByRole("status").filter({ hasText: text });

/** Extra leagues that only need to be listed: no teams, never synced by a job. */
async function addLeagues(email: string, names: string[]): Promise<void> {
  for (const name of names) {
    await db().query(
      `with league as (
         insert into leagues (platform, external_id, season, name, scoring_rules, roster_slots, last_synced_at)
         values ('sleeper', $1, 2026, $2, '{}', '[]', now() - interval '1 hour') returning id)
       insert into league_memberships (user_id, league_id)
       select u.id, league.id from users u, league where u.email = $3`,
      [`extra-${email}-${name}`, name, email],
    );
  }
}

/** Connecting just synced the league: date that back, or Refresh is politely refused. */
async function allowRefresh(email: string): Promise<void> {
  await db().query(
    `update sync_runs set finished_at = now() - interval '1 hour', created_at = now() - interval '1 hour'
       where requested_by = (select id from users where email = $1)`,
    [email],
  );
}

/** Answer matching requests only once the returned function is called. */
async function hold(page: Page, url: string, method: string, answer: (route: Route) => Promise<void>) {
  let release!: () => void;
  const released = new Promise<void>((resolve) => (release = resolve));
  await page.route(url, async (route) => {
    if (route.request().method() !== method) return route.fallback();
    await released;
    await answer(route);
  });
  return release;
}

const serverError = (route: Route) => route.fulfill({ status: 500, json: { code: "error", detail: "broke" } });

/** What a job lookup answers. Made up here, not fetched: a fetch in flight as a test ends fails it. */
function jobAnswer(route: Route, status: "running" | "done" | "failed"): Promise<void> {
  const job_id = new URL(route.request().url()).pathname.split("/").pop();
  return route.fulfill({ json: { job_id, status } });
}

/**
 * Keep every job "running" until the returned function is called, then answer "done", so the
 * test doesn't wait on how fast the worker is.
 */
async function holdJobs(page: Page): Promise<() => void> {
  let status: "running" | "done" = "running";
  await page.route("**/api/v1/jobs/*", (route) => jobAnswer(route, status));
  return () => {
    status = "done";
  };
}

test("the More sheet switches between several leagues: recent ones, all of them, search", async ({ page }) => {
  const { email } = await newConnectedUser(page, "picker");
  await addLeagues(email, ["Alumni", "Bakery", "Cousins", "Dynasty", "Office", "Friday", "Garage", "Harbor", "Island"]);
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await moreTab(page).click();
  const sheet = moreSheet(page);
  await sheet.getByRole("button", { name: /^Switch league/ }).click();
  await expect(sheet.getByRole("group", { name: "Recent leagues" }).getByRole("button")).toHaveCount(4); // 3 + All

  await sheet.getByRole("button", { name: "All 10 leagues" }).click();
  await expect(sheet.getByRole("group", { name: "All leagues" }).getByRole("button")).toHaveCount(10);
  for (let i = 0; i < 16; i++) {
    await page.keyboard.press("Tab"); // never out of the sheet, never onto what the list covers
    expect(
      await sheet.evaluate((el) => el.contains(document.activeElement) && !document.activeElement!.closest("[inert]")),
    ).toBe(true);
  }
  await sheet.getByLabel("Search leagues").fill("zzz");
  await expect(sheet.getByText("No league matches.")).toBeVisible();
  await sheet.getByLabel("Search leagues").fill("off");
  await sheet
    .getByRole("group", { name: "All leagues" })
    .getByRole("button", { name: /Office/ })
    .click();

  // Only the list closes; the sheet stays, now on the league picked.
  await expect(sheet.getByLabel("Search leagues")).toHaveCount(0);
  await expect(sheet.getByRole("button", { name: /^Switch league. Now Office/ })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);
});

test("the sheet still follows a swipe after the league picker opens", async ({ page }) => {
  const { email } = await newConnectedUser(page, "swipe");
  await addLeagues(email, ["Office"]);
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await moreTab(page).click();
  const sheet = moreSheet(page);
  await sheet.getByRole("button", { name: /^Switch league/ }).click();
  await expect(sheet.getByRole("group", { name: "Recent leagues" })).toBeVisible();
  await page.waitForTimeout(500); // let it finish growing
  const before = (await sheet.boundingBox())!;
  await page.mouse.move(before.x + 40, before.y + 15);
  await page.mouse.down();
  await page.mouse.move(before.x + 40, before.y + 75, { steps: 5 });
  await expect.poll(async () => (await sheet.boundingBox())!.y - before.y).toBeGreaterThan(40);
  await page.mouse.up();
});

test("More closes when the page changes under it, or the window gets wide", async ({ page }) => {
  await newConnectedUser(page, "close");
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await page.getByRole("link", { name: "Lineup" }).click();
  await expect(page).toHaveURL(/\/lineup$/);
  await moreTab(page).click();
  await expect(moreSheet(page)).toBeVisible();
  await page.goBack(); // the phone's Back button
  await expect(page).toHaveURL(/\/$/);
  await expect(moreSheet(page)).toHaveCount(0);

  await moreTab(page).click();
  await expect(moreSheet(page)).toBeVisible();
  await page.setViewportSize({ width: 1280, height: 800 });
  await expect(moreSheet(page)).toHaveCount(0);
  await expect(page.locator("body")).not.toHaveCSS("overflow", "hidden");
});

test("one sync at a time: More can't start a second, and the first still reports", async ({ page }) => {
  const { email } = await newConnectedUser(page, "onesync");
  await addLeagues(email, ["Office"]);
  await allowRefresh(email);
  const release = await holdJobs(page);
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await moreTab(page).click();
  const sheet = moreSheet(page);
  // The fixture league sorts first, so it is the one shown.
  await sheet.getByRole("button", { name: "Refresh", exact: true }).click();
  await sheet.getByRole("button", { name: /^Switch league/ }).click();
  await sheet.getByRole("button", { name: /Office/ }).click();
  await expect(sheet.getByRole("button", { name: /^Switch league. Now Office/ })).toBeVisible();
  await expect(sheet.getByRole("button", { name: "Refresh", exact: true })).toBeDisabled();
  release();
  await expect(toast(page, "League updated")).toBeVisible();
  await expect(sheet.getByRole("button", { name: "Refresh", exact: true })).toBeEnabled();
});

test("a sync started in Settings still reports after you leave it", async ({ page }) => {
  const { email } = await newConnectedUser(page, "leavesync");
  await allowRefresh(email);
  const release = await holdJobs(page);
  await page.goto("/settings");
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(toast(page, "Syncing in the background…")).toBeVisible();
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Lineup" }).click();
  await expect(page).toHaveURL(/\/lineup$/);
  release();
  await expect(toast(page, "League updated")).toBeVisible();
});

const TEAM_FAILED = "Couldn't save the team. Try again.";

test("a team change that fails is reported even if its row is chosen again", async ({ page }) => {
  await newConnectedUser(page, "teamfail");
  await page.goto("/settings");
  const row = page.getByRole("main").getByRole("button", { name: new RegExp(FIXTURE_LEAGUE) });

  const release = await hold(page, "**/api/v1/leagues/*", "PATCH", serverError);
  await page.getByLabel("My team").selectOption({ label: "Team 2 (manager2)" });
  await row.click(); // choosing the same row again must not forget the save
  await expect(page.getByLabel("My team")).toBeDisabled();
  release();
  await expect(toast(page, TEAM_FAILED)).toBeVisible();
});

test("a team change that fails is reported after you have left Settings", async ({ page }) => {
  await newConnectedUser(page, "teamleft");
  await page.goto("/settings");
  const release = await hold(page, "**/api/v1/leagues/*", "PATCH", serverError);
  await page.getByLabel("My team").selectOption({ label: "Team 2 (manager2)" });
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Lineup" }).click();
  await expect(page).toHaveURL(/\/lineup$/);
  release();
  await expect(toast(page, TEAM_FAILED)).toBeVisible();
});

test("a disconnect or sign out that fails says so and changes nothing", async ({ page }) => {
  await signIn(page, uniqueEmail("failboth"));
  await connectPrivateLeague(page);
  await page.route("**/api/v1/platforms/espn", serverError);
  await page.route("**/api/auth/sign-out", serverError);
  await page.goto("/settings");
  await page.getByRole("button", { name: /^ESPN\s*Connected/ }).click();
  await page.getByRole("button", { name: "Disconnect" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Disconnect" }).click();
  await expect(toast(page, "Couldn't disconnect. Try again.")).toBeVisible();
  await expect(page.getByRole("button", { name: /^ESPN\s*Connected/ })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(toast(page, "Couldn't sign out. Try again.")).toBeVisible();
  await expect(page).toHaveURL(/\/settings$/);
  await expect(page.getByRole("button", { name: "Sign out" })).toBeEnabled();
});

test("disconnecting before a league's first sync says it is disconnected, not syncing", async ({ page }) => {
  const email = uniqueEmail("nosync");
  await signIn(page, email);
  const leagueId = await connectPrivateLeague(page);
  expect(
    (await page.request.delete("/api/v1/platforms/espn", { headers: { origin: new URL(page.url()).origin } })).status(),
  ).toBe(204);
  await db().query("update leagues set last_synced_at = null where id = $1", [leagueId]);
  await page.goto("/lineup");
  await expect(page.getByRole("heading", { name: "ESPN is disconnected" })).toBeVisible();
  await expect(page.getByText(PRIVATE_NAME).first()).toBeVisible();
});

/** Remember whether a message was ever shown: a toast is gone again before a late check. */
async function watchFor(page: Page, text: string): Promise<() => Promise<boolean>> {
  await page.evaluate((needle) => {
    new MutationObserver(() => {
      if (document.body.textContent?.includes(needle)) document.body.dataset.seen = "yes";
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  }, text);
  return () => page.evaluate(() => document.body.dataset.seen === "yes");
}

const SYNC_FAILED = "Sync failed. Try again in a minute.";

/** Start a sync from Settings and keep it "running"; call the result to answer the job's lookups. */
async function watchedSync(page: Page, label: string) {
  const { email } = await newConnectedUser(page, label);
  await addLeagues(email, ["Office"]);
  await allowRefresh(email);
  let answer: "running" | "gone" | "failed" = "running";
  await page.route("**/api/v1/jobs/*", (route) =>
    answer === "gone"
      ? route.fulfill({ status: 404, json: { code: "not_found", detail: "No such job" } })
      : jobAnswer(route, answer),
  );
  await page.goto("/settings");
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(toast(page, "Syncing in the background…")).toBeVisible();
  return (next: "gone" | "failed") => {
    answer = next;
  };
}

test("unfollowing the league being synced drops the sync without calling it failed", async ({ page }) => {
  const answer = await watchedSync(page, "unfollowsync");
  const seen = await watchFor(page, SYNC_FAILED);
  await page.getByRole("button", { name: "Unfollow" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Unfollow" }).click();
  await expect(toast(page, "League removed")).toBeVisible();
  // Only now that the unfollow is saved is the job what the API says about one of a league you no
  // longer follow. Sooner, a false "failed" could be overwritten by "League removed" unseen.
  answer("gone");
  await page.waitForTimeout(4_000); // several of the once-a-second job lookups
  expect(await seen()).toBe(false);
});

for (const [answered, how] of [
  ["failed", "the sync fails"],
  ["gone", "its job can't be found though the league is still followed"],
] as const) {
  test(`a sync is still reported as failed when ${how}`, async ({ page }) => {
    const answer = await watchedSync(page, `syncfail${answered}`);
    answer(answered);
    await expect(toast(page, SYNC_FAILED)).toBeVisible({ timeout: 20_000 });
  });
}

test("on a laptop, appearance and the app card sit on the left; on a phone the order is unchanged", async ({
  page,
}) => {
  await newConnectedUser(page, "columns");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/settings");
  const main = page.getByRole("main");
  const heading = async (name: string) => (await main.getByRole("heading", { name, exact: true }).boundingBox())!;
  await expect(main.getByRole("radiogroup", { name: "Theme" })).toHaveCount(1);
  const [leagues, connections, appearance, league, account] = [
    await heading("Leagues"),
    await heading("Connections"),
    await heading("Appearance"),
    await heading("League"),
    await heading("Account"),
  ];
  expect(appearance.x).toBe(leagues.x);
  expect(appearance.y).toBeGreaterThan(connections.y);
  expect(league.x).toBeGreaterThan(leagues.x);
  expect(account.x).toBe(league.x);
  const card = (await main.getByText("No Huddle app").boundingBox())!;
  expect(card.x, "the app card is on the left too").toBeLessThan(league.x);

  // The narrowest laptop: the left column is narrow, and the card's name still fits on one line.
  await page.setViewportSize({ width: 1024, height: 800 });
  await expect.poll(async () => (await main.getByText("No Huddle app").boundingBox())!.height).toBeLessThan(30);
  await page.setViewportSize(PHONE);
  await expect(main.getByRole("heading", { name: "League", exact: true })).toHaveCount(0);
  const order = [];
  for (const name of ["Leagues", "Connections", "Appearance", "Account"]) order.push((await heading(name)).y);
  expect(order).toEqual([...order].sort((a, b) => a - b));
});

test("closing the install steps on a laptop puts focus back on Show steps", async ({ page }) => {
  await newConnectedUser(page, "stepsfocus");
  await page.goto("/settings");
  const button = page.getByRole("button", { name: "Show steps" });
  const dialog = page.getByRole("dialog", { name: "Install No Huddle" });
  for (const width of [1440, 1024]) {
    await page.setViewportSize({ width, height: 800 });
    await button.focus();
    await page.keyboard.press("Enter");
    await expect(dialog).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toHaveCount(0);
    await expect(button, `Escape at ${width}`).toBeFocused();
    await page.keyboard.press("Enter");
    await dialog.getByRole("button", { name: "Close" }).press("Enter");
    await expect(dialog).toHaveCount(0);
    await expect(button, `Close at ${width}`).toBeFocused();
  }
});
