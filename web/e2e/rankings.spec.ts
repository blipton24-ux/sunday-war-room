/**
 * Rankings (P6, ADR-146 to ADR-148, ADR-151) against the seeded world: a reference list in tiers,
 * an owner filter and search, and every row opens the player sheet.
 */
import { expect, test } from "@playwright/test";

const BREAKOUT = "Jaydon Blue"; // a free agent in the seed

test.describe("Rankings", () => {
  test("opens on the rest of season in tiers, ranked league-wide", async ({ page }) => {
    await page.goto("/rankings");
    await expect(page.getByRole("heading", { name: "Rankings", level: 1 })).toBeVisible();
    await expect(page.getByRole("button", { name: "Rest of season" })).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("heading", { name: "Tier 1" })).toBeVisible();
    await expect(page.getByRole("button", { name: /^1 ?\./ })).toBeVisible();
  });

  test("search finds a player by name and keeps his league-wide rank", async ({ page }) => {
    await page.goto("/rankings");
    const first = page.getByRole("button", { name: /^1 ?\./ });
    await expect(first).toBeVisible();
    await page.getByRole("textbox", { name: "Search players" }).fill(BREAKOUT.toLowerCase());
    await expect(page.getByText(/^1 match/)).toBeVisible();
    const row = page.getByRole("button", {
      name: new RegExp(`^\\d+ ?\\..*${BREAKOUT}`),
    });
    await expect(row).toBeVisible();
    await expect(row).not.toHaveAccessibleName(/^1 ?\./);
    await page.getByRole("textbox", { name: "Search players" }).fill("zzzz");
    await expect(page.getByText('No player named "zzzz"')).toBeVisible();
    await page.getByRole("button", { name: "Clear search" }).last().click();
    await expect(first).toBeVisible();
  });

  test("the owner filter shows only your players, with the Volt edge", async ({ page }) => {
    await page.goto("/rankings");
    await page.getByRole("button", { name: "My team" }).click();
    const rows = page.getByRole("listitem").getByRole("button");
    await expect(rows.first()).toBeVisible();
    for (const text of await rows.allInnerTexts()) expect(text).toContain("Your team");
    await expect(page.locator("ol li button.before\\:bg-brand").first()).toBeVisible();
    await page.getByRole("button", { name: "Free agents" }).click();
    await expect(page.getByRole("button", { name: new RegExp(BREAKOUT) })).toBeVisible();
  });

  test("switching rest of season and this week keeps the filters and search (review fix)", async ({ page }) => {
    await page.goto("/rankings");
    await page.getByRole("group", { name: "Position" }).getByRole("button", { name: "RB", exact: true }).click();
    await page.getByRole("button", { name: "Free agents" }).click();
    await page.getByRole("textbox", { name: "Search players" }).fill("blue");
    await page.getByRole("button", { name: "This week" }).click();
    await page.getByRole("button", { name: "Rest of season" }).click();
    await expect(
      page.getByRole("group", { name: "Position" }).getByRole("button", { name: "RB", exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("button", { name: "Free agents" })).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("textbox", { name: "Search players" })).toHaveValue("blue");
    await expect(page.getByRole("button", { name: new RegExp(BREAKOUT) })).toBeVisible();
  });

  test("this week: one Points column, right-most, each number labelled proj, so far or scored", async ({ page }) => {
    await page.goto("/rankings");
    await expect(page.getByRole("heading", { name: "Tier 1" })).toBeVisible();
    await page.getByRole("button", { name: "This week" }).click();
    const empty = page.getByRole("heading", { name: "Projecting players" });
    const points = page.getByTestId("week-points");
    await expect(empty.or(points.first())).toBeVisible();
    // The seed may hold no week projections for the screens' model (V-60): then only the empty
    // state can be checked.
    test.skip(await empty.isVisible(), "the seed has no week projections for this model (V-60)");
    await expect(page.getByTestId("rankings-column").getByText("Points", { exact: true })).toBeVisible();
    await expect(page.getByText(/proj for the rest\. Week \d+\./)).toBeVisible();
    const layout = await page.locator("ol li button").evaluateAll((rows) =>
      rows.slice(0, 30).map((row) => {
        const cell = row.querySelector<HTMLElement>("[data-testid=week-points]")!;
        const word = cell.querySelector("small")!.textContent;
        const last = row.lastElementChild === cell;
        return { word, last, right: Math.round(cell.getBoundingClientRect().right) };
      }),
    );
    expect(layout.length).toBeGreaterThan(0);
    for (const r of layout) {
      expect(["proj", "so far", "scored"]).toContain(r.word);
      expect(r.last).toBe(true);
    }
    expect(new Set(layout.map((r) => r.right)).size).toBe(1); // lined up on every row
  });

  test("team chips are never cut off", async ({ page }) => {
    await page.goto("/rankings");
    await expect(page.getByRole("heading", { name: "Tier 1" })).toBeVisible();
    const clipped = await page.locator("ol li button").evaluateAll((rows) =>
      rows.slice(0, 40).flatMap((row) => {
        const chip = [...row.querySelectorAll("span")].find(
          (s) => /^[A-Z]{2,3}$/.test(s.textContent ?? "") && s.style.backgroundColor,
        );
        if (!chip) return [];
        const c = chip.getBoundingClientRect();
        const r = row.getBoundingClientRect();
        const full = chip.scrollWidth <= chip.clientWidth + 1 && c.width > 12 && c.right <= r.right;
        return full ? [] : [row.textContent];
      }),
    );
    expect(clipped).toEqual([]);
  });

  test("tapping a player opens his sheet", async ({ page }) => {
    await page.goto("/rankings");
    // The desktop project: the sheet is the right-hand panel, named after the player.
    const row = page.getByRole("button", { name: /^2 ?\./ });
    const name = (await row.innerText()).split("\n").find((t) => /[a-z]/.test(t))!;
    await row.click();
    const panel = page.getByRole("complementary", { name });
    await expect(panel).toBeVisible();
    await expect(panel.getByRole("heading", { name: /^Season/ })).toBeVisible();
    await expect(row).toHaveAttribute("aria-current", "true");
  });
});
