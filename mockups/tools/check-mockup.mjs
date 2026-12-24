#!/usr/bin/env node
// Checks a clickable mockup inside its device frames and saves screenshots. See README.md.
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));

/** The nearest folder above this one that holds web/<rel> (a git worktree has no node_modules of its own). */
function findUp(rel) {
  for (let dir = here; ; dir = path.dirname(dir)) {
    if (existsSync(path.join(dir, "web", rel))) return path.join(dir, "web", rel);
    if (dir === path.dirname(dir)) throw new Error(`web/${rel} not found above ${here}`);
  }
}

const argv = process.argv.slice(2);
const file = argv.find((a, i) => !a.startsWith("--") && !(argv[i - 1] || "").startsWith("--"));
const flag = (name) => (argv.includes(`--${name}`) ? argv[argv.indexOf(`--${name}`) + 1] : undefined);
if (!file) {
  console.error("Usage: node check-mockup.mjs <mockup.html> [--config f.json] [--out dir] [--themes light,dark]\n" +
    "  [--widths 1400,390,360] [--states a,b] [--click selector] [--motion selector] [--at 0,100,300] [--frames selector]");
  process.exit(2);
}
const config = flag("config") ? JSON.parse(readFileSync(flag("config"), "utf8")) : {};
const list = (name, fallback) => (flag(name) ? flag(name).split(",") : config[name] || fallback);
const themes = list("themes", ["light", "dark"]);
const widths = list("widths", [1400, 390, 360]).map(Number);
// A state is a name (sent as ?state=name) or {name, query, click: [selectors]}.
const states = list("states", ["normal"]).map((s) => (typeof s === "string" ? { name: s, query: `state=${s}` } : s));
const frames = flag("frames") || config.frames || ".phone, .desk";
const clicks = flag("click") ? [flag("click")] : config.click || [];
const motion = flag("motion") || config.motion;
const at = list("at", [0, 100, 200, 300]).map(Number);
const out = path.resolve(flag("out") || "check-output");
mkdirSync(out, { recursive: true });

const { chromium } = createRequire(import.meta.url)(path.dirname(findUp("node_modules/playwright/package.json")));
const url = (query) => `${pathToFileURL(path.resolve(file)).href}?${query}`;
const results = new Map(); // check name -> { ran, problems:Set, skip }
const check = (name) => results.get(name) || results.set(name, { ran: 0, problems: new Set(), skip: "" }).get(name);
["frames", "tap targets", "contrast", "sideways scroll", "console errors", "Escape closes", "reduced motion", "tokens"]
  .forEach(check);

/** The app's own token values, by theme, from web/src/app/globals.css. */
function appTokens() {
  const css = readFileSync(findUp("src/app/globals.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const tokens = { light: {}, dark: {} };
  for (const [, selector, body] of css.matchAll(/([^{}]+)\{([^{}]*--base:[^{}]*)\}/g)) {
    const theme = selector.includes("light") ? "light" : "dark";
    for (const [, key, value] of body.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) tokens[theme][key] = value.trim();
  }
  return tokens;
}

// Runs in the page. Looks only inside the frames, so the mockup's own toolbar is never judged.
function audit(frameSelector) {
  const ctx = Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true });
  const rgba = (color) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const over = (top, under) => [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
  const lum = (c) => {
    const [r, g, b] = c.slice(0, 3).map((v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const chain = (el) => (el ? [el, ...chain(el.parentElement)] : []);
  const shown = (el) =>
    !el.closest("[inert],[hidden]") &&
    el.getClientRects().length > 0 &&
    getComputedStyle(el).visibility !== "hidden" &&
    chain(el).every((e) => +getComputedStyle(e).opacity > 0.05);
  const name = (el) =>
    (el.getAttribute("aria-label") || el.textContent.trim() || el.className || el.tagName).toString().replace(/\s+/g, " ").slice(0, 40);

  const found = { frames: 0, taps: [], low: [], wide: [] };
  const controls = "button,a[href],select,input:not([type=hidden]),textarea,[role=button],[role=switch],[role=radio],[role=tab],[role=menuitem]";
  for (const frame of document.querySelectorAll(frameSelector)) {
    if (!frame.getClientRects().length) continue;
    found.frames++;
    for (const el of frame.querySelectorAll(controls)) {
      if (!shown(el) || el.disabled) continue;
      if (el.offsetWidth < 44 || el.offsetHeight < 44) found.taps.push(`"${name(el)}" is ${el.offsetWidth}x${el.offsetHeight}`);
    }
    for (const el of [frame, ...frame.querySelectorAll("*")]) {
      const text = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
      const field = el.matches("input,select,textarea");
      if ((!text && !field) || el.closest("svg,:disabled,[aria-hidden=true],option") || !shown(el)) continue;
      let back = [255, 255, 255, 1];
      for (const e of chain(el).reverse()) back = over(rgba(getComputedStyle(e).backgroundColor), back);
      const ink = rgba(getComputedStyle(el).color);
      ink[3] *= chain(el).reduce((a, e) => a * +getComputedStyle(e).opacity, 1);
      const [a, b] = [lum(over(ink, back)), lum(back)];
      const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      if (ratio < 4.5) found.low.push(`"${(text || el.value || "").slice(0, 30)}" is ${ratio.toFixed(2)}:1`);
    }
    for (const el of [frame, ...frame.querySelectorAll("*")]) {
      if (el.closest("[inert],[data-xscroll]") || !/(auto|scroll)/.test(getComputedStyle(el).overflowX)) continue;
      if (el.scrollWidth > el.clientWidth + 1) found.wide.push(`${el.className || el.tagName} scrolls ${el.scrollWidth - el.clientWidth}px`);
    }
  }
  const page = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if (page > 0) found.wide.push(`the page scrolls ${page}px`);
  return found;
}

const dialogs = "[role=dialog],[role=alertdialog],[role=menu]";
const openDialogs = (page) =>
  page.evaluate(([f, d]) => [...document.querySelectorAll(f)].flatMap((frame) => [...frame.querySelectorAll(d)])
    .filter((el) => el.getClientRects().length && !el.closest("[inert],[hidden]")).length, [frames, dialogs]);

const browser = await chromium.launch({ channel: "msedge" });
const app = appTokens();
const used = new Map(); // --click selector -> found at least once

async function open(state, theme, width, reducedMotion) {
  const page = await browser.newPage({ viewport: { width, height: width < 700 ? 844 : 1000 }, reducedMotion, colorScheme: theme });
  const where = `[${state.name} ${theme} ${width}]`;
  page.on("console", (m) => m.type() === "error" && check("console errors").problems.add(`${where} ${m.text()}`));
  page.on("pageerror", (e) => check("console errors").problems.add(`${where} ${e.message}`));
  await page.goto(url(`${state.query || ""}&theme=${theme}`));
  await page.evaluate(([f, t]) => {
    document.documentElement.dataset.theme = t;
    document.querySelectorAll(f).forEach((el) => (el.dataset.theme = t));
    return document.fonts.ready;
  }, [frames, theme]);
  await page.waitForTimeout(150);
  for (const selector of [...clicks, ...(state.click || [])]) {
    // a state or width may not have the control; it is a failure only if no page ever had it
    const target = page.locator(selector).first();
    const there = await target.isVisible();
    used.set(selector, used.get(selector) || there);
    if (there) await target.click();
    await page.waitForTimeout(150);
  }
  return { page, where };
}

for (const state of states) {
  for (const theme of themes) {
    for (const width of widths) {
      const { page, where } = await open(state, theme, width, "no-preference");
      await page.waitForTimeout(600);
      const found = await page.evaluate(audit, frames);
      const add = (key, items) => {
        check(key).ran++;
        items.forEach((i) => check(key).problems.add(`${where} ${i}`));
      };
      add("frames", found.frames ? [] : [`no element matches "${frames}"`]);
      if (found.frames) {
        add("tap targets", found.taps);
        add("contrast", found.low);
      }
      add("console errors", []);
      if (width <= 430) add("sideways scroll", found.wide);
      await page.evaluate(() => scrollTo(0, 0));
      await page.screenshot({ path: path.join(out, `${state.name}-${theme}-${width}.png`), fullPage: true, animations: "disabled" });

      if (width === widths[0]) {
        // tokens: only for mockups that use the app's token names
        const mine = await page.evaluate(([f, keys]) => {
          const el = document.querySelector(f);
          const style = el && getComputedStyle(el);
          return style ? Object.fromEntries(keys.map((k) => [k, style.getPropertyValue(k).trim()])) : {};
        }, [frames, Object.keys(app[theme] || {})]);
        if (mine["--base"]) {
          const tidy = (v) => v.toLowerCase().replace(/\s+/g, "").replace(/(^|[^\d])0\./g, "$1.");
          add("tokens", Object.entries(mine).filter(([k, v]) => v && tidy(v) !== tidy(app[theme][k]))
            .map(([k, v]) => `${k} is ${v}, the app has ${app[theme][k]}`));
        } else check("tokens").skip = "the mockup does not use the app's token names";

        // Escape: every open sheet or dialog must close (a sub view may take one press first)
        const before = await openDialogs(page);
        if (before) {
          check("Escape closes").ran++;
          let left = before;
          for (let i = 0; i < before * 3 && left; i++) {
            const target = page.locator(frames).locator(dialogs).locator("button:visible").first();
            if (await target.count()) await target.focus().catch(() => {});
            await page.keyboard.press("Escape");
            await page.waitForTimeout(450);
            left = await openDialogs(page);
          }
          if (left) check("Escape closes").problems.add(`${where} ${left} still open after Escape`);
        }
      }
      await page.close();
    }

    // reduced motion: nothing may still be animating, and no transition may take time
    const { page, where } = await open(state, theme, widths[0], "reduce");
    const moving = await page.evaluate((f) => {
      const bad = document.getAnimations().filter((a) => {
        const t = a.effect.getComputedTiming();
        return a.playState === "running" && (t.duration > 10 || t.iterations === Infinity);
      }).map((a) => `animation on ${a.effect.target?.className || a.effect.target?.tagName}`);
      for (const frame of document.querySelectorAll(f))
        for (const el of frame.querySelectorAll("*"))
          if (getComputedStyle(el).transitionDuration.split(",").some((d) => parseFloat(d) > 0.02))
            bad.push(`transition on ${el.className || el.tagName}`);
      return bad;
    }, frames);
    check("reduced motion").ran++;
    moving.forEach((m) => check("reduced motion").problems.add(`${where} ${m}`));
    await page.close();

    if (motion) {
      const { page } = await open(state, theme, widths[0], "no-preference");
      await page.waitForTimeout(600);
      if (!(await page.locator(motion).first().isVisible())) {
        await page.close();
        continue;
      }
      await page.locator(motion).first().click();
      for (const ms of at) {
        await page.evaluate((t) => document.getAnimations().forEach((a) => { a.pause(); a.currentTime = t; }), ms);
        await page.screenshot({ path: path.join(out, `${state.name}-${theme}-motion-${ms}ms.png`) });
      }
      await page.close();
    }
  }
}
await browser.close();
for (const [selector, seen] of used) if (!seen) check("frames").problems.add(`--click "${selector}" was never found`);

let failed = false;
console.log(`\n${path.basename(file)}: ${states.length} state(s), ${themes.join("/")}, widths ${widths.join("/")}`);
for (const [key, { ran, problems, skip }] of results) {
  const status = problems.size ? "FAIL" : ran ? "PASS" : "SKIP";
  failed ||= problems.size > 0;
  console.log(`${status}  ${key}${status === "SKIP" ? `: ${skip || "nothing to test"}` : ""}${problems.size ? ` (${problems.size})` : ""}`);
  [...problems].slice(0, 6).forEach((p) => console.log(`      ${p}`));
  if (problems.size > 6) console.log(`      and ${problems.size - 6} more`);
}
console.log(`Screenshots: ${out}`);
process.exit(failed ? 1 : 0);
