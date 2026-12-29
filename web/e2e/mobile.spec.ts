/**
 * Every screen on a phone (iPhone 14 size, touch). The UI spec promises: bottom tabs, one-handed
 * use, touch targets of at least 44 px, nothing wider than the screen. (Verification Gaps V-01.)
 * Screenshots are attached to each test for a human look.
 */
import { expect, test, type Locator, type Page } from "@playwright/test";

const SCREENS: [path: string, heading: RegExp][] = [
  ["/", /^Home$/],
  ["/lineup", /^Lineup$/],
  ["/matchup", /^Matchup$/],
  ["/accuracy", /^Accuracy$/],
  ["/rankings", /^Rankings$/],
  ["/waivers", /^Waivers$/],
  ["/trades", /^Trades$/],
  ["/settings", /^Settings$/],
];
const MIN_TOUCH = 44;

async function shot(page: Page, name: string): Promise<void> {
  await test.info().attach(name, { body: await page.screenshot({ fullPage: true }), contentType: "image/png" });
}

async function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
}

async function size(
  page: Page,
  name: string | RegExp,
  role: "button" | "link" = "button",
  within?: Locator,
) {
  const box = await (within ?? page).getByRole(role, { name }).first().boundingBox();
  expect(box, `${name} should be on screen`).not.toBeNull();
  return box!;
}

/** How far the Volt mark is from covering exactly this tab, in px. */
async function markOffset(bar: Locator, tab: Locator): Promise<number> {
  const mark = (await bar.locator(".tab-mark").boundingBox())!;
  const box = (await tab.boundingBox())!;
  return Math.max(...(["x", "y", "width", "height"] as const).map((k) => Math.abs(mark[k] - box[k])));
}

test.describe("phone layout", () => {
  for (const [path, heading] of SCREENS) {
    test(`${path} fits the screen and doesn't scroll sideways`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await page.waitForLoadState("networkidle");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      await shot(page, `phone${path === "/" ? "-home" : path.replace("/", "-")}`);
    });
  }

  // ADR-112: the score strip on top, the title with the week switcher, the league underneath.
  // Lineup, not Home: Home has no week switcher (ADR-121).
  for (const width of [390, 360]) {
    test(`the score strip and the title row fit at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await page.goto("/lineup");
      const strip = page.locator("header");
      await expect(strip.getByText("You", { exact: true })).toBeVisible();
      await expect(strip.getByText("LIVE")).toBeVisible();
      await expect(strip.getByRole("img", { name: /chance to win/ })).toBeVisible();
      const title = (await page.getByRole("heading", { name: "Lineup", level: 1 }).boundingBox())!;
      const stepper = (await page.getByRole("button", { name: "Previous week" }).boundingBox())!;
      expect(title.x + title.width, "title ends before the week switcher").toBeLessThanOrEqual(stepper.x + 1);
      // The league name is not repeated under the title (ADR-145).
      await expect(page.locator("main").getByText(/^Fixture League/)).toHaveCount(0);
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      await shot(page, `phone-shell-${width}`);
    });
  }

  test("navigation is the floating tab bar, not the desktop sidebar (ADR-172)", async ({ page }) => {
    await page.goto("/");
    const nav = page.getByRole("navigation", { name: "Main" });
    await expect(nav).toHaveCount(1); // the other one is hidden at this width
    const box = (await nav.boundingBox())!;
    const viewport = page.viewportSize()!;
    expect(viewport.height - (box.y + box.height), "floats 12px off the bottom").toBeCloseTo(12, 0);
    expect(box.height).toBeCloseTo(62, 0);
    expect(box.x, "clear of the left edge").toBeGreaterThanOrEqual(8);
    expect(box.x + box.width / 2, "centered").toBeCloseTo(viewport.width / 2, 0);
    for (const name of ["Home", "Lineup", "Matchup"]) {
      const tab = await size(page, name, "link", nav);
      expect(tab.height, `${name} tab height`).toBeGreaterThanOrEqual(MIN_TOUCH);
      expect(tab.width, `${name} tab width`).toBeGreaterThanOrEqual(MIN_TOUCH);
    }
    const more = await size(page, "More", "button", nav);
    expect(more.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    await expect(nav.getByRole("link", { name: "Chat" })).toHaveCount(0); // hidden until P5 (ADR-097)
  });

  test("tapping a tab changes screens and highlights it", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Lineup" }).tap();
    await expect(page).toHaveURL(/\/lineup$/);
    await expect(page.getByRole("heading", { name: "Lineup" })).toBeVisible();
    await page.getByRole("link", { name: "Matchup", exact: true }).tap();
    await expect(page).toHaveURL(/\/matchup$/);
  });

  test("a league row in Settings opens its sheet, and Close puts it away (ADR-162)", async ({ page }) => {
    await page.goto("/settings");
    await page.getByRole("main").getByRole("button", { name: /Fixture League/ }).tap();
    const sheet = page.getByRole("dialog");
    await expect(sheet.getByLabel("My team")).toBeVisible();
    await expect(sheet.getByRole("button", { name: "Refresh league" })).toBeVisible();
    await sheet.getByRole("button", { name: "Close" }).tap();
    await expect(sheet).toHaveCount(0);
  });

  // ADR-166. One followed league here, so the card names it and there is no picker.
  test("More opens a sheet with the league, refresh and the other screens, not sign out", async ({ page }) => {
    await page.goto("/");
    const more = page.getByRole("navigation", { name: "Main" }).getByRole("button", { name: "More" });
    await more.tap();
    const sheet = page.getByRole("dialog", { name: "More" });
    await expect(sheet.getByText("Fixture League")).toBeVisible();
    await expect(sheet.getByText(/^Synced /)).toBeVisible();
    await expect(sheet.getByRole("button", { name: "Refresh" })).toBeVisible();
    for (const name of ["Rankings", "Waivers", "Trades", "Accuracy", "Settings", "Connect a league"]) {
      const box = await size(page, name, "link", sheet);
      expect(box.height, `${name} height`).toBeGreaterThanOrEqual(MIN_TOUCH);
    }
    await expect(sheet.getByRole("button", { name: "Sign out" })).toHaveCount(0); // ADR-163
    // While More is open it is the only tab marked (the approved mockup).
    const bar = page.getByRole("navigation", { name: "Main" });
    await expect(bar.getByRole("link", { name: "Home" })).not.toHaveAttribute("data-on");
    await expect(bar.locator("[data-on]")).toHaveCount(1);
    await expect.poll(() => markOffset(bar, more)).toBeLessThanOrEqual(1);
    // The grab handle is also a Close button, for anyone without Escape or a swipe.
    await sheet.getByRole("button", { name: "Close" }).tap();
    await expect(sheet).toHaveCount(0);
    await more.tap();
    await shot(page, "phone-more");
    await page.keyboard.press("Escape");
    await expect(sheet).toHaveCount(0);
    await expect(more).toBeFocused();
    await more.tap();
    await sheet.getByRole("link", { name: "Accuracy" }).tap();
    await expect(page).toHaveURL(/\/accuracy$/);
    await expect(sheet).toHaveCount(0);
  });

  test("the top of the screen fits and every control is big enough to tap", async ({ page }) => {
    await page.goto("/lineup");
    await expect(page.getByRole("heading", { name: "Lineup", level: 1 })).toBeVisible();
    const viewport = page.viewportSize()!;
    const controls: [string, "button" | "link"][] = [
      ["No Huddle, home", "link"],
      ["Previous week", "button"],
      ["Week 9", "button"],
      ["Next week", "button"],
    ];
    for (const [name, role] of controls) {
      const box = await size(page, name, role);
      expect(box.x, `${name} left edge`).toBeGreaterThanOrEqual(0);
      expect(box.x + box.width, `${name} right edge`).toBeLessThanOrEqual(viewport.width);
      expect(Math.min(box.width, box.height), `${String(name)} touch size`).toBeGreaterThanOrEqual(MIN_TOUCH);
    }
  });

  test("player rows are easy to tap and open the sheet without sideways scroll", async ({ page }) => {
    await page.goto("/lineup");
    const row = page.getByRole("button", { name: /Zay Flowers/ });
    expect((await row.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    await row.tap();
    const sheet = page.getByRole("dialog", { name: /Zay Flowers/ });
    await expect(sheet.getByRole("heading", { name: "Why" })).toBeVisible();
    const close = (await sheet.getByRole("button", { name: "Close" }).boundingBox())!;
    expect(Math.min(close.width, close.height)).toBeGreaterThanOrEqual(MIN_TOUCH);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    await shot(page, "phone-lineup-sheet");
    // Close returns to the lineup; Escape (a keyboard on a tablet) does too (ADR-098).
    await sheet.getByRole("button", { name: "Close" }).tap();
    await expect(sheet).toHaveCount(0);
    await row.tap();
    await expect(sheet).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(sheet).toHaveCount(0);
  });

  test("Tab stays inside the player sheet", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Zay Flowers/ }).tap();
    const sheet = page.getByRole("dialog", { name: /Zay Flowers/ });
    await expect(sheet.getByRole("heading", { name: "Why" })).toBeVisible();
    for (const key of ["Tab", "Shift+Tab"]) {
      for (let i = 0; i < 6; i++) {
        await page.keyboard.press(key);
        expect(await sheet.evaluate((el) => el.contains(document.activeElement)), `${key} ${i + 1}`).toBe(true);
      }
    }
  });

  // Regression: ISSUE-001 — found by /qa on 2026-12-18. Only a 13px strip at the top of the sheet
  // took the swipe, so pulling down by the name did nothing.
  test("the sheet closes on a swipe down from the top 44px, not just the 13px grab handle", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Zay Flowers/ }).tap();
    const sheet = page.getByRole("dialog", { name: /Zay Flowers/ });
    await expect(sheet.getByRole("heading", { name: "Why" })).toBeVisible();
    // Wait for the slide-up to finish, or `top` is measured mid-motion.
    await expect.poll(() => sheet.evaluate((e) => e.getAnimations().filter((a) => a.playState === "running").length)).toBe(0);
    const top = (await sheet.boundingBox())!.y;
    const cdp = await page.context().newCDPSession(page);
    const x = 120;
    const touch = (type: string, y?: number) =>
      cdp.send("Input.dispatchTouchEvent", { type, touchPoints: y == null ? [] : [{ x, y }] });
    await touch("touchStart", top + 28); // 28px down: outside the old strip, inside the new zone
    for (let i = 1; i <= 10; i++) await touch("touchMove", top + 28 + i * 40);
    await touch("touchEnd");
    await expect(sheet).toHaveCount(0);
  });

  // Regression: ISSUE-006 — found by /qa on 2026-12-18. A short drag that did not close the sheet
  // restarted its slide-up entrance, so it dropped to the bottom and rose again.
  test("a short drag on the sheet snaps back without replaying the entrance", async ({ page }) => {
    await page.goto("/lineup");
    await page.getByRole("button", { name: /Zay Flowers/ }).tap();
    const sheet = page.getByRole("dialog", { name: /Zay Flowers/ });
    await expect(sheet.getByRole("heading", { name: "Why" })).toBeVisible();
    const running = () => sheet.evaluate((e) => e.getAnimations().filter((a) => a.playState === "running").length);
    await expect.poll(running).toBe(0); // the slide-up has finished
    const top = (await sheet.boundingBox())!.y;
    const cdp = await page.context().newCDPSession(page);
    const touch = (type: string, y?: number) =>
      cdp.send("Input.dispatchTouchEvent", { type, touchPoints: y == null ? [] : [{ x: 120, y }] });
    await touch("touchStart", top + 10);
    for (let i = 1; i <= 6; i++) await touch("touchMove", top + 10 + i * 5); // 30px: under the 90px close line
    await touch("touchEnd");
    await expect(sheet).toBeVisible();
    // The snap-back is a short transform transition, never the 300px slide-up animation.
    await expect.poll(async () => (await sheet.boundingBox())!.y, { timeout: 1500 }).toBeLessThanOrEqual(top + 1);
    expect(await running()).toBe(0);
  });

  test("the call's Open Sleeper button is easy to tap", async ({ page }) => {
    await page.goto("/lineup");
    const open = page.getByRole("link", { name: /Open Sleeper/ });
    expect((await open.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    await shot(page, "phone-lineup-call");
  });

  test("Waivers: the best add opens the player sheet, and the Add button stays easy to tap", async ({ page }) => {
    await page.goto("/waivers");
    await page.getByRole("button", { name: "Rest of Season" }).tap(); // the seed has no week projections (V-60)
    const card = page.getByRole("region", { name: "Best add" });
    const open = card.getByRole("button", { name: /Jaydon Blue/ });
    expect((await open.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    expect((await card.getByRole("link", { name: /on Sleeper/ }).boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    await open.tap();
    const sheet = page.getByRole("dialog", { name: /Jaydon Blue/ });
    await expect(sheet.getByRole("heading", { name: /Jaydon Blue/ })).toBeVisible();
    await expect(sheet.getByText(/points projected|No projection yet/)).toBeVisible();
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    await shot(page, "phone-waivers-sheet");
    await sheet.getByRole("button", { name: "Close" }).tap();
    await expect(sheet).toHaveCount(0);
  });

  test("the matchup board keeps both teams and scores readable", async ({ page }) => {
    await page.goto("/matchup");
    await expect(page.getByText(/^\d+% to win$/).first()).toBeVisible();
    for (const text of ["Team 1", "J. Love"]) await expect(page.getByText(text).first()).toBeVisible();
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});

test.describe("connecting a private ESPN league on a phone", () => {
  // Copying the two cookies can't be done on a phone, so the step says so and offers an email.
  test("says to use a computer, emails a link, and lets a computer user carry on", async ({ page }) => {
    await page.goto("/onboarding?platform=espn&cookies=1");
    await expect(page.getByRole("heading", { name: "Finish this on a computer" })).toBeVisible();
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    await shot(page, "phone-espn-cookies");

    const email = page.getByRole("button", { name: "Email me a link" });
    expect((await email.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    await email.tap();
    await expect(page.getByRole("status").filter({ hasText: "Sent. Open it on your computer." })).toBeVisible();

    await page.getByRole("button", { name: /on a computer anyway/ }).tap();
    await expect(page.getByRole("heading", { name: "Connect your private ESPN league" })).toBeVisible();
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});

test.describe("a small phone (360 px wide)", () => {
  test.use({ viewport: { width: 360, height: 640 } });

  for (const [path, heading] of SCREENS) {
    test(`${path} still fits`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await page.waitForLoadState("networkidle");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }

  test("the header controls all stay on screen", async ({ page }) => {
    await page.goto("/lineup");
    await expect(page.getByRole("heading", { name: "Lineup", level: 1 })).toBeVisible();
    for (const name of ["Previous week", "Next week"]) {
      const box = await size(page, name);
      expect(box.x + box.width).toBeLessThanOrEqual(360);
    }
  });
});

// ADR-105: 200% zoom on a 640 px window leaves 320 CSS px; every screen must reflow, not scroll sideways.
test.describe("200% zoom (320 CSS px wide)", () => {
  test.use({ viewport: { width: 320, height: 640 } });

  for (const [path, heading] of SCREENS) {
    test(`${path} reflows`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await page.waitForLoadState("networkidle");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }
});

// Matchup on a phone (ADR-129, ADR-134): the strip grows into the scoreboard, shrinks into the slim
// strip as the rows scroll, and the rows stay right under it the whole way.
test.describe("the Matchup scoreboard on a phone", () => {
  test("shrinks into the slim strip as you scroll, and tapping it goes back up", async ({ page }) => {
    await page.goto("/matchup");
    const toTop = page.getByRole("button", { name: /Back to the top/ });
    // The slim strip is not reachable (inert) while the board is grown, and the board is while slim.
    const inert = (sel: string) =>
      page.evaluate((s) => (document.querySelector(s) as HTMLElement).inert, sel);
    await expect(page.getByText(/^\d+% to win$/).first()).toBeVisible(); // the grown board
    await expect.poll(() => inert("header > div.relative")).toBe(true);

    // Half way: the rows keep the same distance below the board while it shrinks.
    const gaps = await page.evaluate(async () => {
      const layer = document.querySelector("header > div.absolute")!;
      const card = document.querySelector('section[aria-label="Starters head to head"]')!;
      const gap = () => card.getBoundingClientRect().top - layer.getBoundingClientRect().bottom;
      const before = gap();
      window.scrollTo(0, 60);
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      return { before, during: gap(), height: layer.getBoundingClientRect().height };
    });
    expect(Math.abs(gaps.during - gaps.before), "gap under the board while it shrinks").toBeLessThanOrEqual(2);

    await page.evaluate(() => window.scrollTo(0, 800));
    await expect.poll(() => inert("header > div.relative")).toBe(false);
    await expect(toTop).toBeVisible();
    expect((await toTop.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    await shot(page, "phone-matchup-scrolled");

    await toTop.click();
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(0);
    await expect.poll(() => inert("header > div.relative")).toBe(true);
    await shot(page, "phone-matchup-grown");
  });

  test("a half-way scroll settles open or slim, never stuck in between", async ({ page }) => {
    await page.goto("/matchup");
    await expect(page.getByText(/^\d+% to win$/).first()).toBeVisible();
    const extra = await page.evaluate(() => {
      const layer = document.querySelector("header > div.absolute") as HTMLElement;
      return layer.getBoundingClientRect().height - document.querySelector("header")!.clientHeight;
    });
    await page.evaluate((y) => window.scrollTo(0, y), Math.round(extra * 0.3));
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(0);
    await page.evaluate((y) => window.scrollTo(0, y), Math.round(extra * 0.7));
    await expect.poll(() => page.evaluate(() => Math.round(window.scrollY))).toBe(Math.round(extra));
  });

  test("tapping a player opens the sheet; the opponent's rows are tappable too", async ({ page }) => {
    await page.goto("/matchup");
    const rows = page.getByRole("group", { name: /^QB: / });
    const mine = rows.getByRole("button").first();
    expect((await mine.boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    await rows.getByRole("button").nth(1).tap(); // the opponent's quarterback
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).tap();
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  test("Around the league rows are a comfortable tap, and the page fits at 320px", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 700 });
    await page.goto("/matchup");
    const league = page.getByRole("region", { name: "Around the league" });
    await league.scrollIntoViewIfNeeded();
    expect((await league.getByRole("button").first().boundingBox())!.height).toBeGreaterThanOrEqual(MIN_TOUCH);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});

// ADR-172: the floating glass tab bar.
test.describe("the floating tab bar", () => {
  const bar = (page: Page) => page.getByRole("navigation", { name: "Main" });
  const tabs = (page: Page) => bar(page).locator("a, button");

  for (const width of [390, 360, 320]) {
    test(`four tabs fit at ${width}px, none clipped`, async ({ page }) => {
      await page.setViewportSize({ width, height: 700 });
      await page.goto("/");
      await expect(tabs(page)).toHaveText(["Home", "Lineup", "Matchup", "More"]);
      for (const tab of await tabs(page).all()) {
        const box = (await tab.boundingBox())!;
        expect(Math.min(box.width, box.height)).toBeGreaterThanOrEqual(MIN_TOUCH);
        expect(box.x).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width).toBeLessThanOrEqual(width);
        expect(await tab.evaluate((el) => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(0);
        // At normal text size: four equal tabs, in a 62px pill.
        expect([Math.round(box.width), Math.round(box.height)]).toEqual([74, 54]);
      }
      await shot(page, `phone-bar-${width}`);
    });
  }

  test("Volt sits behind the whole selected tab and follows you", async ({ page }) => {
    await page.goto("/");
    for (const name of ["Home", "Lineup", "Matchup"]) {
      const tab = bar(page).getByRole("link", { name });
      await tab.tap();
      await expect(tab).toHaveAttribute("aria-current", "page");
      await expect.poll(() => markOffset(bar(page), tab)).toBeLessThanOrEqual(1);
    }
  });

  // The page is scrolled to its end: nothing on it may still be under the bar.
  for (const [path, heading] of SCREENS) {
    test(`${path} scrolls its last row clear of the bar`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await page.waitForLoadState("networkidle");
      await expect
        .poll(async () => {
          const top = (await bar(page).boundingBox())!.y;
          const lowest = await page.evaluate(async () => {
            window.scrollTo(0, document.documentElement.scrollHeight);
            await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
            // Only what is painted: a closed panel or an inner list keeps boxes it doesn't show.
            const painted = (el: Element) => {
              if (!el.checkVisibility() || el.closest(".sr-only")) return 0;
              let bottom = el.getBoundingClientRect().bottom;
              for (let box = el.parentElement; box && box !== document.body; box = box.parentElement) {
                if (getComputedStyle(box).overflowY !== "visible") bottom = Math.min(bottom, box.getBoundingClientRect().bottom);
              }
              return bottom;
            };
            return Math.max(...[...document.querySelectorAll("main *")].map(painted));
          });
          return lowest - top;
        })
        .toBeLessThanOrEqual(0);
    });
  }

  for (const width of [390, 800]) {
    test(`a toast shows above the bar at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await page.goto("/");
      const box = (await bar(page).boundingBox())!;
      const bottom = await page
        .locator('div[role="status"][aria-live="polite"].fixed')
        .evaluate((el) => window.innerHeight - parseFloat(getComputedStyle(el).bottom));
      expect(bottom).toBeLessThanOrEqual(box.y);
    });
  }

  /** Holds back the next screen's data until `release` is called: a slow connection. */
  async function slowRoute(page: Page, path: string): Promise<() => void> {
    let release = () => {};
    const gate = new Promise<void>((resolve) => (release = resolve));
    await page.route(
      (url) => url.pathname === path,
      async (route) => {
        await gate;
        await route.continue().catch(() => {}); // an abandoned request is already gone
      },
    );
    return release;
  }

  async function goFromMore(page: Page, name: string): Promise<void> {
    await bar(page).getByRole("button", { name: "More" }).tap();
    const sheet = page.getByRole("dialog", { name: "More" });
    await sheet.getByRole("link", { name }).tap();
    await expect(sheet).toHaveCount(0);
  }

  test("More stays selected while a slow screen loads, with no bounce back", async ({ page }) => {
    const release = await slowRoute(page, "/waivers");
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Home" })).toBeVisible();
    await goFromMore(page, "Waivers");
    await expect(page).toHaveURL(/\/$/); // still waiting
    const more = bar(page).getByRole("button", { name: "More" });
    await expect(more).toHaveAttribute("data-on", "true", { timeout: 1000 });
    await expect(bar(page).locator("[data-on]")).toHaveCount(1);
    release();
    await expect(page).toHaveURL(/\/waivers$/);
    await expect(more).toHaveAttribute("data-on", "true");
  });

  // Home is the harder one: the path never changes, so nothing but the navigation itself can say it's over.
  for (const [name, heading] of [
    ["Home", "Home"],
    ["Lineup", "Lineup"],
  ] as const) {
    test(`leaving a slow screen for ${name} moves the mark there, not stuck on More`, async ({ page }) => {
      const release = await slowRoute(page, "/waivers");
      await page.goto("/");
      await expect(page.getByRole("heading", { name: "Home" })).toBeVisible();
      await goFromMore(page, "Waivers");
      const tab = bar(page).getByRole("link", { name });
      await tab.tap();
      await expect(tab).toHaveAttribute("data-on", "true");
      await expect(bar(page).locator("[data-on]")).toHaveCount(1);
      release();
      await page.waitForLoadState("networkidle");
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await expect(tab).toHaveAttribute("data-on", "true");
    });
  }

  // A navigation that dies without replacing the page: the document answers "no content". The mark
  // must not stay on a screen you never got to.
  test.describe("a screen that never arrives", () => {
    // The service worker would fetch the page itself, out of reach of the route below.
    test.use({ serviceWorkers: "block" });

    const recoveries: [when: string, recover: (page: Page) => Promise<void>][] = [
      [
        "after 20 seconds",
        async (page) => {
          await page.clock.fastForward(8000); // a slow connection is still on its way
          await expect(bar(page).getByRole("button", { name: "More" })).toHaveAttribute("data-on", "true");
          await page.clock.fastForward(13_000);
        },
      ],
      ["when the page is shown again", (page) => page.evaluate(() => void window.dispatchEvent(new Event("pageshow")))],
      [
        "when the page becomes visible",
        (page) => page.evaluate(() => void document.dispatchEvent(new Event("visibilitychange"))),
      ],
      [
        "when More is opened and closed",
        async (page) => {
          await bar(page).getByRole("button", { name: "More" }).tap();
          await page.keyboard.press("Escape");
          await expect(page.getByRole("dialog")).toHaveCount(0);
        },
      ],
    ];
    for (const [when, recover] of recoveries) {
      test(`gives the mark back ${when}`, async ({ page }) => {
        await page.route(
          (url) => url.pathname === "/waivers",
          (route) => route.fulfill({ status: 204 }),
        );
        await page.clock.install();
        await page.goto("/");
        await expect(page.getByRole("heading", { name: "Home" })).toBeVisible();
        await goFromMore(page, "Waivers");
        await page.waitForTimeout(1000); // long enough for the failure to have played out
        await expect(page).toHaveURL(/\/$/);
        await expect(bar(page).getByRole("button", { name: "More" })).toHaveAttribute("data-on", "true");
        await recover(page);
        await expect(bar(page).getByRole("link", { name: "Home" })).toHaveAttribute("data-on", "true");
        await expect(bar(page).locator("[data-on]")).toHaveCount(1);
        await expect(page).toHaveURL(/\/$/);
      });
    }
  });

  // Android: the bottom inset shrinks and grows as Chrome's own bar slides. The page must not.
  test("the room under the page doesn't change as the bottom inset slides", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Home" })).toBeVisible();
    const cdp = await page.context().newCDPSession(page);
    for (const [bottom, gap] of [
      [0, 12],
      [48, 36],
    ] as const) {
      await cdp.send("Emulation.setSafeAreaInsetsOverride", { insets: { bottom, bottomMax: 48 } });
      await expect(page.locator("main")).toHaveCSS("padding-bottom", "118px");
      await expect
        .poll(async () => {
          const box = (await bar(page).boundingBox())!;
          return Math.round(page.viewportSize()!.height - box.y - box.height);
        })
        .toBe(gap);
    }
  });

  test("keyboard focus draws a ring inside the tab", async ({ page }) => {
    await page.goto("/");
    const lineup = bar(page).getByRole("link", { name: "Lineup" });
    await bar(page).getByRole("link", { name: "Home" }).focus();
    await page.keyboard.press("Tab");
    await expect(lineup).toBeFocused();
    await expect(lineup).toHaveCSS("outline-style", "solid");
    await expect(lineup).toHaveCSS("outline-width", "2px");
    await expect(lineup).toHaveCSS("outline-offset", "-2px");
  });

  test("is glass, and solid when asked for less transparency, more contrast or forced colors", async ({ page }) => {
    await page.goto("/");
    const glass = bar(page);
    await expect(glass).toHaveCSS("backdrop-filter", "blur(20px) saturate(1.8)");

    await page.emulateMedia({ contrast: "more" });
    await expect(glass).toHaveCSS("backdrop-filter", "none");
    await page.emulateMedia({ contrast: "no-preference", forcedColors: "active" });
    await expect(glass).toHaveCSS("backdrop-filter", "none");
    await expect(glass).toHaveCSS("border-top-width", "1px");
    // The selected tab is drawn in the system's own highlight pair, not Volt.
    const system = await page.evaluate(() => {
      const probe = document.body.appendChild(document.createElement("i"));
      probe.style.cssText = "forced-color-adjust:none;background:Highlight;color:HighlightText";
      const { backgroundColor, color } = getComputedStyle(probe);
      probe.remove();
      return { backgroundColor, color };
    });
    await expect(glass.locator(".tab-mark")).toHaveCSS("background-color", system.backgroundColor);
    await expect(glass.locator("[data-on]")).toHaveCSS("color", system.color);
    await page.keyboard.press("Tab"); // keyboard focus from here on, so .focus() draws the ring
    await glass.locator("[data-on]").focus();
    // The ring's color transitions in: read it only once that is over.
    await expect.poll(() => glass.locator("[data-on]").evaluate((el) => el.getAnimations().length)).toBe(0);
    await expect(glass.locator("[data-on]")).toHaveCSS("outline-style", "solid");
    await expect(glass.locator("[data-on]")).toHaveCSS("outline-color", system.color);
    await page.emulateMedia({ forcedColors: "none" });
    await expect(glass).toHaveCSS("backdrop-filter", "blur(20px) saturate(1.8)");

    const cdp = await page.context().newCDPSession(page);
    await cdp.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-transparency", value: "reduce" }] });
    await expect(glass).toHaveCSS("backdrop-filter", "none");
  });

  test("nothing in the bar moves under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    const moving = await bar(page).evaluate((nav) =>
      [...nav.querySelectorAll("*")].filter((el) => {
        const s = getComputedStyle(el);
        return parseFloat(s.transitionDuration) > 0.001 || parseFloat(s.transitionDelay) > 0;
      }).length,
    );
    expect(moving).toBe(0);
  });
});

// Text set to 200%. A fixed-width window, not phone emulation: that widens the whole page to fit
// anything that overflows, and the bar is being measured at the phone's real width.
test.describe("the floating tab bar at 200% text", () => {
  test.use({ isMobile: false });

  for (const width of [320, 360]) {
    test(`every label stays readable inside its tab at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 700 });
      await page.goto("/matchup");
      await page.addStyleTag({ content: "html { font-size: 200% }" });
      const bar = page.getByRole("navigation", { name: "Main" });
      await expect(bar.getByRole("link", { name: "Matchup" })).toHaveCSS("font-size", "22.4px"); // not capped
      const { nav, tabs } = await bar.evaluate((el) => ({
        nav: el.getBoundingClientRect().toJSON() as DOMRect,
        tabs: [...el.querySelectorAll("a, button")].map((tab) => {
          const text = [...tab.childNodes].find((node) => node.nodeType === 3 && node.textContent!.trim())!;
          const range = document.createRange();
          range.selectNodeContents(text);
          return {
            tab: tab.getBoundingClientRect().toJSON() as DOMRect,
            label: range.getBoundingClientRect().toJSON() as DOMRect,
          };
        }),
      }));
      expect(nav.left).toBeGreaterThanOrEqual(0);
      expect(nav.right).toBeLessThanOrEqual(width);
      for (const [i, { tab, label }] of tabs.entries()) {
        expect(label.left, `label ${i} left`).toBeGreaterThanOrEqual(tab.left);
        expect(label.right, `label ${i} right`).toBeLessThanOrEqual(tab.right);
        expect(label.bottom, `label ${i} bottom`).toBeLessThanOrEqual(tab.bottom);
        expect(tab.bottom).toBeLessThanOrEqual(nav.bottom);
        if (i > 0) expect(label.left - tabs[i - 1]!.label.right, `space before label ${i}`).toBeGreaterThanOrEqual(6);
      }
      // Volt is behind the selected tab itself: the columns are no longer equal.
      await expect(bar.getByRole("link", { name: "Matchup" })).toHaveCSS("background-color", "rgb(200, 240, 49)");
      await expect(bar.locator(".tab-mark")).toBeHidden();
      await shot(page, `phone-bar-200-${width}`);
    });
  }
});

// The three dials stay side by side on the narrowest phone, "Champion" included; only larger
// text stacks them.
test.describe("Home's dials at 320px", () => {
  test.use({ viewport: { width: 320, height: 640 } });

  const DIALS = /^(Lineup|Strength|Playoffs|Playoff odds|Title odds):/;

  async function champion(page: Page): Promise<void> {
    await page.route("**/api/v1/home*", async (route) => {
      const response = await route.fetch();
      const body = await response.json();
      for (const league of body.leagues) {
        if (!league.gauges) continue;
        league.gauges.odds = {
          playoffs: 1, title: 1, in_playoffs: true, result: "champion",
          out_round: null, reason: null, off_season: false,
        };
      }
      await route.fulfill({ response, json: body });
    });
  }

  for (const state of ["odds", "champion"] as const) {
    test(`three across at normal text (${state})`, async ({ page }) => {
      if (state === "champion") await champion(page);
      await page.goto("/");
      const dials = page.getByRole("img", { name: DIALS });
      await expect(dials).toHaveCount(3);
      if (state === "champion") await expect(dials.nth(2)).toContainText("Champion");
      const boxes = await Promise.all((await dials.all()).map((d) => d.boundingBox()));
      expect(new Set(boxes.map((b) => Math.round(b!.y))).size).toBe(1);
      for (const dial of await dials.all()) {
        const fit = await dial.evaluate((el) => {
          const box = el.getBoundingClientRect();
          const arc = el.querySelector("svg")!.getBoundingClientRect();
          const word = el.querySelector("b")!;
          const range = document.createRange();
          range.selectNodeContents(word);
          const value = range.getBoundingClientRect();
          const title = el.querySelector("h4")!;
          return {
            // the inside edge of the arc: 71 of the drawing's 96 units
            room: (arc.width * 71) / 96 - value.width,
            title: box.width - title.scrollWidth,
          };
        });
        expect(fit.room).toBeGreaterThanOrEqual(0);
        expect(fit.title).toBeGreaterThanOrEqual(-1);
      }
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      await shot(page, `home-320-${state}`);
    });
  }

  test("one under another at 200% text", async ({ page }) => {
    await page.goto("/");
    await page.addStyleTag({ content: "html { font-size: 200% }" });
    const dials = page.getByRole("img", { name: DIALS });
    await expect(dials).toHaveCount(3);
    const boxes = await Promise.all((await dials.all()).map((d) => d.boundingBox()));
    expect(new Set(boxes.map((b) => Math.round(b!.y))).size).toBe(3);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});
