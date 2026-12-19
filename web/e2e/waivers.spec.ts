/**
 * Waivers (P6, ADR-140 to ADR-143) against the seeded world: a FAAB league ($100), where the
 * free agent Jaydon Blue has been a breakout RB, so he is the best add.
 */
import { expect, test, type Page } from "@playwright/test";

const BREAKOUT = "Jaydon Blue";

/**
 * Waivers opens on This Week (ADR-145), but the seed has no week projections for free agents
 * (V-60), so the tests that need the call switch to Rest of Season first.
 */
async function openRestOfSeason(page: Page) {
  await page.goto("/waivers");
  await page.getByRole("button", { name: "Rest of Season" }).click();
}

test.describe("Waivers", () => {
  test("leads with the best add: bid, points and a button to make the move", async ({ page }) => {
    await openRestOfSeason(page);
    await expect(page.getByRole("heading", { name: "Waivers", level: 1 })).toBeVisible();
    await expect(page.getByText(/^\$\d+ of \$100 left to bid\./)).toBeVisible();

    const call = page.getByRole("region", { name: "Best add" });
    await expect(call.getByRole("button", { name: new RegExp(BREAKOUT) })).toBeVisible();
    await expect(call).toContainText(/\+\d+\.\d/);
    await expect(call.getByText(/^(Free agent, add now|On waivers until)/)).toBeVisible();
    await expect(call.getByText("Bid", { exact: true })).toBeVisible();
    await expect(call.getByText("He scores")).toBeVisible();
    const button = call.getByRole("link", { name: /^(Add|Claim) on Sleeper/ });
    await expect(button).toHaveAttribute("href", /^https:\/\/sleeper\.com\/leagues\/[^/]+\/players$/);
    await expect(page.getByText(/weeks 9–17, playoff weeks counting 1\.5 times/)).toBeVisible();
  });

  test("desktop opens the right column on the best add (ADR-143)", async ({ page }) => {
    await openRestOfSeason(page);
    const panel = page.getByRole("complementary", { name: BREAKOUT });
    await expect(panel).toBeVisible();
    await expect(panel.getByRole("heading", { name: BREAKOUT })).toBeVisible();
    // The seed has no week projection for free agents (V-60), so the panel says so; with one it
    // shows the points and the reasons (V-62).
    await expect(panel.getByText(/points projected|No projection yet/)).toBeVisible();
    expect(await panel.innerText()).not.toMatch(/·/); // ADR-142
    // The call card marks who is shown, and does not claim a dialog.
    const card = page.getByRole("region", { name: "Best add" }).getByRole("button", { name: new RegExp(BREAKOUT) });
    await expect(card).toHaveAttribute("aria-current", "true");
    await expect(card).not.toHaveAttribute("aria-haspopup", /./);
  });

  test("lists lineup adds and bench upgrades in sentences, never with dots", async ({ page }) => {
    await openRestOfSeason(page);
    const bench = page.getByRole("region", { name: "Upgrade your bench" });
    await expect(bench).toBeVisible();
    const text = await page.locator("main").innerText();
    expect(text).not.toMatch(/·/); // ADR-142
  });

  test("each list shows at most 3 rows, each with its rank, Value and its own Add (ADR-145)", async ({ page }) => {
    // The seed has one lineup add and no bench upgrades, so give the page 6 of each to show
    // that each list stops at 3.
    await page.route(/\/api\/v1\/leagues\/\d+\/waivers/, async (route) => {
      const body = await (await route.fetch()).json();
      const best = body.players[0];
      if (!best) return route.fulfill({ json: body }); // This Week: the seed has none (V-60)
      const copy = (section: string, n: number) => ({
        ...best,
        section,
        player: { ...best.player, player_id: best.player.player_id + 1000 * (n + 1) + (section === "bench" ? 100 : 0) },
      });
      const players = [best, ...[0, 1, 2, 3, 4].map((n) => copy("lineup", n)), ...[0, 1, 2, 3, 4, 5].map((n) => copy("bench", n))];
      await route.fulfill({ json: { ...body, players } });
    });
    await openRestOfSeason(page);
    for (const name of ["Improve your lineup", "Upgrade your bench"]) {
      const list = page.getByRole("region", { name });
      await expect(list.getByText("Value", { exact: true })).toBeVisible();
      const rows = list.getByRole("listitem");
      await expect(rows).toHaveCount(3);
      for (let i = 0; i < 3; i++) {
        const add = rows.nth(i).getByRole("link", { name: /^(Add|Claim) on Sleeper: / });
        await expect(add).toHaveAttribute("href", /^https:\/\/sleeper\.com\/leagues\//);
        await expect(rows.nth(i).getByRole("button")).toContainText(/RB/);
      }
    }
    // The made-up copies are not on Rankings, so the rank shows on the real player, in the call.
    await expect(page.getByRole("region", { name: "Best add" })).toContainText(/RB\d+, /);
  });

  test("opens on This Week, in Title Case (ADR-145)", async ({ page }) => {
    await page.goto("/waivers");
    await expect(page.getByRole("button", { name: "This Week" })).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("button", { name: "Rest of Season" })).toHaveAttribute("aria-pressed", "false");
    // The seed has no 2.1.0 projections for free agents this week (V-60), so the screen shows
    // either the week's footnote or the "projecting" state; both prove the switch took effect.
    await expect(
      page.getByText(/Scores and Adds are points in week 9\.|Free agents are projected after each sync/),
    ).toBeVisible();
  });

  test("the API matches what the screen shows", async ({ page }) => {
    await page.goto("/");
    const leagues = await (await page.request.get("/api/v1/leagues")).json();
    const res = await page.request.get(`/api/v1/leagues/${leagues[0].id}/waivers`);
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.waiver_kind).toBe("faab");
    expect(body.players[0].player.name).toBe(BREAKOUT);
    expect(body.players[0].section).toBe("lineup");
    expect(body.players[0].gain_per_week).toBeGreaterThanOrEqual(0.5);
  });
});
