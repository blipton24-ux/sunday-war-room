/**
 * Waivers (P6, ADR-140 to ADR-143) against the seeded world: a FAAB league ($100), where the
 * free agent Jaydon Blue has been a breakout RB, so he is the best add.
 */
import { expect, test } from "@playwright/test";

const BREAKOUT = "Jaydon Blue";

test.describe("Waivers", () => {
  test("leads with the best add: bid, points and a button to make the move", async ({ page }) => {
    await page.goto("/waivers");
    await expect(page.getByRole("heading", { name: "Waivers", level: 1 })).toBeVisible();
    await expect(page.getByText(/^\$\d+ of \$100 left to bid\./)).toBeVisible();

    const call = page.getByRole("region", { name: "Best add" });
    await expect(call.getByRole("heading", { name: BREAKOUT })).toBeVisible();
    await expect(call).toContainText(/\+\d+\.\d/);
    await expect(call.getByText(/^(Free agent, add now|On waivers until)/)).toBeVisible();
    await expect(call.getByText("Bid", { exact: true })).toBeVisible();
    await expect(call.getByText("He scores")).toBeVisible();
    const button = call.getByRole("link", { name: /^(Add|Claim) on Sleeper/ });
    await expect(button).toHaveAttribute("href", /^https:\/\/sleeper\.com\/leagues\/[^/]+\/players$/);
    await expect(page.getByText(/weeks 9–17, playoff weeks counting 1\.5 times/)).toBeVisible();
  });

  test("lists lineup adds and bench upgrades in sentences, never with dots", async ({ page }) => {
    await page.goto("/waivers");
    const bench = page.getByRole("region", { name: "Upgrade your bench" });
    await expect(bench).toBeVisible();
    await expect(bench.getByText("Adds", { exact: true })).toBeVisible();
    const text = await page.locator("main").innerText();
    expect(text).not.toMatch(/·/); // ADR-142
  });

  test("the switch changes to this week only", async ({ page }) => {
    await page.goto("/waivers");
    const thisWeek = page.getByRole("button", { name: "This week" });
    await expect(page.getByRole("button", { name: "Rest of season" })).toHaveAttribute("aria-pressed", "true");
    await thisWeek.click();
    await expect(thisWeek).toHaveAttribute("aria-pressed", "true");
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
