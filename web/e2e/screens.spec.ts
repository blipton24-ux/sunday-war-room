/**
 * Every screen, as a signed-in user, against the seeded world (api/tests/e2e_seed.py):
 * "Team 1" has a starter on bye, one in progress, a questionable TE, a QB who boomed, and two
 * swaps to make. (Verification Gaps V-02, V-04, V-05, V-06.)
 */
import { expect, test, type Page } from "@playwright/test";

import { FIXTURE_LEAGUE, MY_TEAM } from "./support/helpers";

async function api<T = unknown>(page: Page, path: string): Promise<T> {
  const res = await page.request.get(path);
  expect(res.status(), path).toBe(200);
  return res.json();
}

test.describe("Home (ADR-118 to ADR-122)", () => {
  test("answers 'do I need to do anything?': gauges, then the swaps to make", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Home", level: 1 })).toBeVisible();
    // Always the current week: no week switcher on Home.
    await expect(page.getByRole("button", { name: /^Week \d+$/ })).toHaveCount(0);
    await expect(page.getByRole("img", { name: /^Lineup: \d+\/\d+ slots at their best, 2 swaps to make$/ })).toBeVisible();
    await expect(page.getByRole("img", { name: /^Strength: \d+(st|nd|rd|th) of \d+ for the rest of the season$/ })).toBeVisible();
    await expect(page.getByRole("img", { name: /^Playoffs: \d+–\d+(–\d+)?, \d+(st|nd|rd|th) of \d+/ })).toBeVisible();

    const now = page.locator("section", { has: page.getByRole("heading", { name: "Before kickoff" }) });
    await expect(now.getByText("2 swaps")).toBeVisible();
    await expect(now.getByText("Harris", { exact: true })).toBeVisible();
    await expect(now.getByText("Allen is on bye")).toBeVisible();
    await now.getByRole("link", { name: "Fix my lineup" }).click();
    await expect(page).toHaveURL(/\/lineup$/);
  });

  test("suggests the top waiver add and recaps last week", async ({ page }) => {
    await page.goto("/");
    const improve = page.locator("section", { has: page.getByRole("heading", { name: "Improve your team" }) });
    await expect(improve.getByText(/Jaydon Blue is (a free agent|on waivers)/)).toBeVisible();
    await expect(improve.getByText(/a week to your lineup/)).toBeVisible();
    const recap = page.locator("section", { has: page.getByRole("heading", { name: "Last week" }) });
    await expect(recap.getByText(/^Week 8: [\d.]+ to [\d.]+$/)).toBeVisible();
    await expect(recap.getByText(/Now \d+–\d+/)).toBeVisible();
    await improve.getByRole("link", { name: /Jaydon Blue/ }).click();
    await expect(page).toHaveURL(/\/waivers$/);
  });

  test("the score and accuracy cards are gone from Home (ADR-118)", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Before kickoff" })).toBeVisible();
    await expect(page.getByText("How we've been doing")).toHaveCount(0);
    await expect(page.getByText("Heads up")).toHaveCount(0);
    await expect(page.getByText(/Projected final/)).toHaveCount(0);
  });
});

test.describe("Lineup", () => {
  const call = (page: Page) => page.getByRole("region", { name: "The call" });
  // The player sheet: a dialog on a phone, the right-hand column on desktop (ADR-098, ADR-104).
  const sheetOf = (page: Page, name: RegExp) =>
    page.getByRole("dialog", { name }).or(page.getByRole("complementary", { name }));

  test("the call leads: each swap with its slot, the reason, the win chance and Open Sleeper (ADR-123, ADR-128)", async ({ page }) => {
    await page.goto("/lineup");
    await expect(call(page)).toBeVisible();
    await expect(call(page).getByText(/Start Harris, sit Allen/)).toBeVisible();
    await expect(call(page).getByText("Allen is on bye")).toBeVisible();
    await expect(call(page).getByText(/^\+28\.\d$/)).toBeVisible();
    await expect(call(page).getByText(/Win chance \d+% → \d+%/)).toBeVisible();
    await expect(call(page).getByRole("group", { name: /: start .*Harris, sit Keenan Allen, gains 28\.\d points/ })).toBeVisible();
    const open = call(page).getByRole("link", { name: /Open Sleeper/ });
    await expect(open).toHaveAttribute("href", /^https:\/\/sleeper\.com\/leagues\/\d+\/team$/);
    await expect(open).toHaveAttribute("target", "_blank");
    // The old score card and Top performers shelf are gone (ADR-123).
    await expect(page.getByRole("heading", { name: "Top performers" })).toHaveCount(0);
  });

  test("rows show live, final and bye states, with tags only on the rows the call changes (ADR-125)", async ({ page }) => {
    await page.goto("/lineup");
    const row = (name: string) => page.getByRole("button", { name: new RegExp(name) });
    await expect(page.getByRole("heading", { name: "Starters" })).toBeVisible();
    await expect(row("Ja'Marr Chase")).toContainText("proj"); // live: points so far, projection small
    await expect(row("Ja'Marr Chase").getByLabel("locked")).toBeVisible();
    await expect(row("Jordan Love")).toContainText("Final");
    await expect(row("Keenan Allen")).toContainText("bye");
    await expect(row("Keenan Allen")).toContainText("SIT");
    await expect(row("Harris")).toContainText("START");
    await expect(row("Zay Flowers")).toContainText("SIT"); // the second swap: Vaki in at FLEX
    await expect(row("Hockenson")).toContainText("Q");
    await expect(row("Jordan Love")).not.toContainText(/START|SIT|CLOSE/);
  });

  test("desktop opens the right column on the player the call starts (ADR-128)", async ({ page }) => {
    await page.goto("/lineup");
    await expect(sheetOf(page, /Harris/)).toBeVisible();
    // Regression: ISSUE-004 — the row shown in the panel says so, and rows don't claim a dialog.
    const shown = page.getByRole("button", { name: /Harris/ });
    await expect(shown).toHaveAttribute("aria-current", "true");
    await expect(shown).not.toHaveAttribute("aria-haspopup", /./);
  });

  test("desktop: the player card scrolls on its own, beside the lineup", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 520 });
    await page.goto("/lineup");
    const card = sheetOf(page, /Harris/);
    await expect(card).toBeVisible();
    // Taller than the window, so it scrolls inside itself instead of being cut off.
    await expect(card).toHaveCSS("overflow-y", "auto");
    // Scrolling the card leaves the page where it was.
    await card.hover();
    const pageY = await page.evaluate(() => scrollY);
    await page.mouse.wheel(0, 300);
    await expect.poll(() => card.evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
    expect(await page.evaluate(() => scrollY)).toBe(pageY);
    // Scrolling the lineup moves only the lineup: the page, the title row and the card stay.
    const list = page.getByTestId("lineup-column");
    const before = await card.evaluate((e) => e.scrollTop);
    await list.hover();
    await page.mouse.wheel(0, 400);
    await expect.poll(() => list.evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
    expect(await page.evaluate(() => scrollY)).toBe(pageY);
    expect(await card.evaluate((e) => e.scrollTop)).toBe(before);
    await expect(page.getByRole("heading", { name: "Lineup", level: 1 })).toBeInViewport();
  });

  // Regression: the first card sat flush against the top of the scrolling column, so its top
  // border and corners were clipped ("You're set" looked cut off).
  test("the first card in the desktop lineup column is not clipped at the top", async ({ page }) => {
    await page.goto("/lineup");
    const column = page.getByTestId("lineup-column");
    await expect(column.locator("> *").first()).toBeVisible();
    const gap = await column.evaluate((c) => {
      const first = c.firstElementChild as HTMLElement;
      return first.getBoundingClientRect().top - c.getBoundingClientRect().top;
    });
    expect(gap).toBeGreaterThanOrEqual(3);
  });

  test("tapping a player opens the sheet: range, reasons, last games and what the numbers mean", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Zay Flowers/ }).click();
    const sheet = sheetOf(page, /Zay Flowers/);
    await expect(sheet).toBeVisible();
    await expect(sheet.getByRole("img", { name: /^Range [\d.]+ to [\d.]+, projection [\d.]+$/ })).toBeVisible();
    await expect(sheet.getByText("8 times in 10, he lands in this range.").first()).toBeVisible();
    await expect(sheet.getByRole("heading", { name: /^Why [\d.]+$/ })).toBeVisible();
    await expect(sheet.getByRole("heading", { name: /^Last 5 games/ })).toBeVisible(); // ADR-128
    await expect(sheet.getByRole("img", { name: /^Last games: Week \d/ })).toBeVisible();
    await sheet.getByText("What these numbers mean").click();
    await expect(sheet.getByText("Frozen at kickoff")).toBeVisible();
  });

  test("a finished game's sheet shows what he scored against the projection", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Jordan Love/ }).click();
    const sheet = sheetOf(page, /Jordan Love/);
    await expect(sheet.getByText(/points scored · projected [\d.]+/)).toBeVisible();
    await expect(sheet.getByRole("img", { name: /, scored [\d.]+$/ })).toBeVisible();
  });

  test("a player on bye says so instead of showing a range", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Keenan Allen/ }).click();
    const sheet = sheetOf(page, /Keenan Allen/);
    await expect(sheet.getByText("On bye this week.")).toBeVisible();
    await expect(sheet.getByRole("img", { name: /^Range/ })).toHaveCount(0);
  });

  test("after Open Sleeper, coming back checks Sleeper and keeps the call (ADR-124)", async ({ page, context }) => {
    await page.goto("/lineup");
    await context.route("https://sleeper.com/**", (r) => r.fulfill({ body: "sleeper" }));
    const [popup] = await Promise.all([
      context.waitForEvent("page"),
      call(page).getByRole("link", { name: /Open Sleeper/ }).click(),
    ]);
    await popup.close();
    await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
    await expect(call(page).getByRole("status")).toContainText("Checking Sleeper…");
    await expect(call(page).getByRole("link", { name: /Open Sleeper/ })).toBeVisible({ timeout: 20_000 });
    await expect(call(page).getByText(/Start Harris, sit Allen/)).toBeVisible();
  });
});


test.describe("Matchup", () => {
  test("shows the scoreboard, the projected winner and both lineups side by side", async ({ page }) => {
    const matchup = await api(page, "/api/v1/leagues/1/matchup?week=9");
    await page.goto("/matchup");
    await expect(page.getByRole("heading", { name: "Matchup" })).toBeVisible();
    await expect(page.getByText(MY_TEAM, { exact: true }).first()).toBeVisible();
    await expect(page.getByText(matchup.opponent.name, { exact: true }).first()).toBeVisible();
    // A game is still in progress, so it shows a projection with a win chance, not a final result.
    await expect(page.getByText("Projected to win")).toBeVisible();
    await expect(page.getByText(/\d+% win chance/)).toBeVisible();
    await expect(page.getByText("Live").first()).toBeVisible();
    // Nine starters on each side, joined by their slot.
    await expect(page.getByText("Jordan Love").first()).toBeVisible();
    for (const slot of ["QB", "RB", "WR", "TE", "FLEX", "DST"]) {
      await expect(page.getByText(slot, { exact: true }).first()).toBeVisible();
    }
    await expect(page.getByText(/live, updated/)).toBeVisible(); // a game is on (P2 live)
  });

  test("tells you about league rules it can't score yet", async ({ page }) => {
    await page.goto("/matchup");
    await expect(page.getByText(/Not scored yet in projections: .*st_ff/)).toBeVisible();
  });
});

test.describe("Accuracy", () => {
  test("explains the grading and shows real results by position and week", async ({ page }) => {
    await page.goto("/accuracy");
    await expect(page.getByRole("heading", { name: "Accuracy" })).toBeVisible();
    await expect(page.getByText(/frozen when the player's game kicks off/)).toBeVisible();
    for (const label of ["Typical miss", "Inside 80% range", "Lean"]) {
      await expect(page.getByText(label, { exact: true }).first()).toBeVisible(); // the stat cards
    }
    const weeks = page.locator("section", { has: page.getByRole("heading", { name: "Week by week" }) });
    await expect(weeks.getByText("Week 8")).toBeVisible();
    await expect(weeks.getByText("Week 9")).toBeVisible();
    const positions = page.locator("section", { has: page.getByRole("heading", { name: "By position" }) });
    for (const pos of ["QB", "RB", "WR", "TE"]) await expect(positions.getByText(pos, { exact: true })).toBeVisible();
  });
});

test.describe("Settings", () => {
  test("shows the account, the connected platform, my team and the theme choices", async ({ page }) => {
    await page.goto("/settings");
    await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
    await expect(page.getByText(/@example\.com$/)).toBeVisible();
    await expect(page.getByText("@fixtureuser")).toBeVisible();
    await expect(page.getByText(FIXTURE_LEAGUE).first()).toBeVisible();
    await expect(page.getByLabel("My team").locator("option:checked")).toHaveText(new RegExp(`^${MY_TEAM} `));
    // First visit follows the phone's setting; dark and light are explicit overrides.
    await expect(page.getByRole("radio", { name: "Match my phone" })).toBeChecked();
    for (const name of ["Dark", "Light"]) await expect(page.getByRole("radio", { name })).toBeVisible();
    await expect(page.getByText("Add it to your home screen")).toBeVisible();
  });

  test("a regular user has no model preview switch and no preview banner (ADR-081)", async ({ page }) => {
    await page.goto("/settings");
    await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
    await expect(page.getByText("Model preview")).toHaveCount(0);
    await expect(page.getByRole("switch", { name: "Model preview" })).toHaveCount(0);
    await page.goto("/lineup");
    await expect(page.getByRole("heading", { name: "Lineup" })).toBeVisible();
    await expect(page.getByText(/Previewing model/)).toHaveCount(0);
  });
});

test.describe("Weeks", () => {
  test("a future week says it isn't here yet and offers the way back", async ({ page }) => {
    await page.goto("/lineup");
    await expect(page.getByRole("heading", { name: "Lineup" })).toBeVisible();
    await page.getByRole("button", { name: "Next week" }).click();
    await expect(page.getByRole("button", { name: "Week 10" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Week 10 isn't here yet" })).toBeVisible();
    // ISSUE-001 (QA 2026-12-17): an empty future week is not a bye, and nobody has played yet.
    await expect(page.locator("header").getByText("Bye week")).toHaveCount(0);
    // Home is always the current week (ADR-118), so the chosen week does not follow it there.
    await page.getByRole("link", { name: "Home" }).first().click();
    await expect(page.getByRole("heading", { name: "Home" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Week 10 isn't here yet" })).toHaveCount(0);
    await page.getByRole("link", { name: "Lineup" }).first().click();
    await page.getByRole("button", { name: "Back to Week 9" }).click();
    await expect(page.getByRole("region", { name: "The call" })).toBeVisible();
  });

  test("a past week shows what happened", async ({ page }) => {
    await page.goto("/matchup");
    await page.getByRole("button", { name: "Previous week" }).click();
    await expect(page.getByRole("button", { name: "Week 8" })).toBeVisible();
    await expect(page.getByText(/Final|won|Projected to win/).first()).toBeVisible();
    await expect(page.getByText(MY_TEAM, { exact: true }).first()).toBeVisible();
  });
});

// ADR-100, ADR-115: losing the connection keeps what's on screen and says why nothing updates.
test.describe("Offline", () => {
  test("the offline banner appears and the screen keeps its data", async ({ page, context }) => {
    await page.goto("/lineup");
    const call = page.getByRole("region", { name: "The call" });
    await expect(call).toBeVisible();
    await context.setOffline(true);
    await expect(page.getByText(/You're offline\. Showing what was last loaded\./)).toBeVisible();
    await expect(call).toBeVisible();
    await context.setOffline(false);
    await expect(page.getByText(/You're offline/)).toHaveCount(0);
  });
});
