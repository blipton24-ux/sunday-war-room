/**
 * Matchup on a laptop (spec docs/Specs/Matchup-Screen.md, ADR-129 to ADR-134) against the seeded
 * world: "Team 1" plays one other team, a game is in progress, the rest of the league is around.
 * The phone behaviour (the strip shrinking on scroll) is in mobile.spec.ts.
 */
import { expect, test, type Page } from "@playwright/test";

import { MY_TEAM } from "./support/helpers";

type Matchup = { opponent: { name: string; starters: { name: string }[] } };
type Board = { games: { mine: boolean; home: { name: string }; away: { name: string } }[] };

async function api<T>(page: Page, path: string): Promise<T> {
  const res = await page.request.get(path);
  expect(res.status(), path).toBe(200);
  return res.json();
}

test.describe("Matchup", () => {
  test("the grown scoreboard sits on top of both lineups, side by side", async ({ page }) => {
    const matchup = await api<Matchup>(page, "/api/v1/leagues/1/matchup?week=9");
    await page.goto("/matchup");
    await expect(page.getByRole("heading", { name: "Matchup", level: 1 })).toBeAttached();
    const board = page.locator("header");
    await expect(board.getByText(MY_TEAM, { exact: true }).first()).toBeVisible();
    await expect(board.getByText(matchup.opponent.name, { exact: true }).first()).toBeVisible();
    // A game is in progress: LIVE, and a win chance, not a final result.
    await expect(board.getByText("LIVE", { exact: true }).first()).toBeVisible();
    await expect(board.getByText(/^\d+% to win$/)).toBeVisible();
    await expect(board.getByRole("img", { name: /% chance to win for Team 1/ }).first()).toBeVisible();
    // One mirrored row per starting slot, with full names on a laptop.
    await expect(page.getByRole("group", { name: /^QB: / })).toHaveCount(1);
    for (const slot of ["QB", "RB", "WR", "TE", "FLEX", "DST"])
      await expect(page.getByRole("group", { name: new RegExp(`^${slot}: `) }).first()).toBeVisible();
    await expect(page.getByText("Jordan Love").first()).toBeVisible();
  });

  test("an empty starting spot says so and leaves everyone else in his own slot", async ({ page }) => {
    // The seeded teams are full, so take the opponent's TE out of the answer (ADR-154).
    await page.route(/\/api\/v1\/leagues\/\d+\/matchup/, async (route) => {
      const res = await route.fetch();
      const body = await res.json();
      body.opponent.starters = body.opponent.starters.filter((p: { slot: string }) => p.slot !== "TE");
      await route.fulfill({ response: res, json: body });
    });
    await page.goto("/matchup");
    await expect(page.getByRole("group", { name: /^TE: .+, against nobody in this spot$/ })).toBeVisible();
    await expect(page.getByText("Nobody in this spot", { exact: true })).toBeVisible();
    await expect(page.getByRole("group", { name: /^DST: .+, against (?!nobody)/ })).toBeVisible();
  });

  test("the live game shows points so far with the clock", async ({ page }) => {
    await page.goto("/matchup");
    await expect(page.getByText(/4:12 - 3rd/).first()).toBeVisible(); // Chase's game clock
    await expect(page.getByText(/Game clocks are down/)).toHaveCount(0);
    await expect(page.getByRole("group", { name: /^WR: Ja'Marr Chase [\d.]+, live, 4:12 - 3rd/ })).toBeVisible();
  });

  test("Benches are folded, and open to both benches", async ({ page }) => {
    await page.goto("/matchup");
    const benches = page.locator("details", { has: page.getByText("Benches", { exact: true }) });
    await expect(benches).toBeVisible();
    await expect(benches).not.toHaveAttribute("open", "");
    await expect(benches.locator("summary")).toContainText(/You [\d.]+, .+ [\d.]+/);
    await benches.locator("summary").click();
    await expect(benches.getByRole("group").first()).toBeVisible();
    await expect(benches.getByText("BN", { exact: true }).first()).toBeVisible();
  });

  test("tells you about league rules it can't score yet", async ({ page }) => {
    await page.goto("/matchup");
    await expect(page.getByText(/Not counted: \d+ of your league's scoring rules/)).toBeVisible();
  });

  test("tapping a player opens his sheet in the right column, and Close brings the league back", async ({ page }) => {
    const matchup = await api<Matchup>(page, "/api/v1/leagues/1/matchup?week=9");
    const theirs = matchup.opponent.starters[0]!.name;
    await page.goto("/matchup");
    await expect(page.getByRole("region", { name: "Around the league" })).toBeVisible();
    await page.getByRole("button", { name: new RegExp(theirs) }).click();
    const panel = page.getByRole("complementary", { name: theirs });
    await expect(panel).toBeVisible();
    await expect(page.getByRole("region", { name: "Around the league" })).toBeHidden();
    await panel.getByRole("button", { name: "Close" }).click();
    await expect(panel).toBeHidden();
    await expect(page.getByRole("region", { name: "Around the league" })).toBeVisible();
  });

  // Owner, 2026-12-20: on desktop the scoreboard stays put and the two sides scroll separately;
  // the open player's panel ends at the bottom of the window.
  test("desktop: the scoreboard stays, and the box score and the player panel scroll separately", async ({ page }) => {
    const matchup = await api<Matchup>(page, "/api/v1/leagues/1/matchup?week=9");
    const theirs = matchup.opponent.starters[0]!.name;
    await page.setViewportSize({ width: 1280, height: 560 });
    await page.goto("/matchup");
    await page.getByRole("button", { name: new RegExp(theirs) }).click();
    const panel = page.getByRole("complementary", { name: theirs });
    await expect(panel).toBeVisible();
    // The panel ends inside the window and scrolls inside itself.
    await expect
      .poll(async () => (await panel.boundingBox())!.y + (await panel.boundingBox())!.height)
      .toBeLessThanOrEqual(560);
    const side = page.getByTestId("matchup-side");
    const main = page.getByTestId("matchup-main");
    const scrolls = (el: typeof side) =>
      el.evaluate((e) => {
        const inner = e.querySelector("aside") ?? e;
        return [e, inner].some((x) => x.scrollHeight > x.clientHeight);
      });
    await expect.poll(() => scrolls(side)).toBe(true);
    // Scrolling either side moves only that side: the page (and so the scoreboard) stays.
    await panel.hover();
    await page.mouse.wheel(0, 300);
    await expect
      .poll(() => side.evaluate((e) => e.scrollTop + (e.querySelector("aside")?.scrollTop ?? 0)))
      .toBeGreaterThan(0);
    await main.hover();
    await page.mouse.wheel(0, 300);
    await expect.poll(() => main.evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
    expect(await page.evaluate(() => scrollY)).toBe(0);
  });

  test("Around the league lists the other games, opens one, and Back returns to yours", async ({ page }) => {
    const board = await api<Board>(page, "/api/v1/leagues/1/scoreboard?week=9");
    const others = board.games.filter((g) => !g.mine);
    expect(others.length).toBeGreaterThan(0);
    await page.goto("/matchup");
    const league = page.getByRole("region", { name: "Around the league" });
    await expect(league.getByRole("button")).toHaveCount(others.length);
    await expect(league.getByRole("button", { name: new RegExp(`${others[0]!.home.name} \\d`) })).toBeVisible();

    await league.getByRole("button", { name: new RegExp(`${others[0]!.home.name} \\d`) }).click();
    const strip = page.locator("header");
    await expect(strip.getByText(others[0]!.home.name, { exact: true }).first()).toBeVisible();
    await expect(strip.getByText(others[0]!.away.name, { exact: true }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Back to my matchup" })).toBeVisible();
    await expect(page.getByRole("region", { name: "Starters head to head" })).toContainText(others[0]!.home.name);

    await page.getByRole("button", { name: "Back to my matchup" }).click();
    await expect(page.getByRole("button", { name: "Back to my matchup" })).toHaveCount(0);
    await expect(page.getByRole("region", { name: "Starters head to head" })).toContainText(MY_TEAM);
  });

  test("tapping the scores in the strip, on another screen, opens Matchup", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("link", { name: /^Matchup: You \d/ }).click();
    await expect(page).toHaveURL(/\/matchup$/);
  });

  test("the slim strip on other screens still has the same score line for a screen reader", async ({ page }) => {
    await page.goto("/lineup");
    await expect(page.getByRole("link", { name: /^Matchup: You [\d.]+ .+ [\d.]+.* \d+% to win$/ })).toBeVisible();
  });
});
