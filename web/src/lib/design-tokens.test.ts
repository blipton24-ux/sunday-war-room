/**
 * DESIGN.md holds the design tokens (ADR-103); src/app/globals.css must use the same values.
 * If this fails, change DESIGN.md and globals.css together.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

const read = (rel: string) => readFileSync(fileURLToPath(new URL(rel, import.meta.url)), "utf-8");

const design = read("../../../DESIGN.md");
const css = read("../app/globals.css");

/** The `colors:` map from DESIGN.md's YAML front matter. */
function designColors(): Record<string, string> {
  const front = design.split(/^---$/m)[1] ?? "";
  const block = front.split(/^colors:\s*$/m)[1]?.split(/^\S/m)[0] ?? "";
  const out: Record<string, string> = {};
  for (const m of block.matchAll(/^\s+([\w-]+):\s*"(#[0-9A-Fa-f]{6})"/gm)) out[m[1]!] = m[2]!.toLowerCase();
  return out;
}

/** The custom properties declared in one theme block of globals.css. */
function cssVars(selector: string): Record<string, string> {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`no ${selector} block in globals.css`);
  const body = css.slice(css.indexOf("{", start) + 1, css.indexOf("}", start));
  const out: Record<string, string> = {};
  for (const m of body.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) out[m[1]!] = m[2]!.toLowerCase();
  return out;
}

// DESIGN.md token -> globals.css variable (the app keeps its older semantic names).
const MAP: Record<string, string> = {
  brand: "brand",
  "on-brand": "on-brand",
  "brand-ink": "accent",
  background: "base",
  surface: "raised",
  raised: "overlay",
  line: "line",
  text: "ink-hi",
  "text-muted": "ink-lo",
  success: "good",
  error: "bad",
  warning: "warn",
};

describe("design tokens", () => {
  const colors = designColors();

  it("reads the colors from DESIGN.md", () => {
    expect(colors.brand).toBe("#c8f031");
    expect(Object.keys(colors).length).toBeGreaterThan(20);
  });

  it.each(Object.entries(MAP))("light theme: %s matches --%s", (token, cssVar) => {
    expect(cssVars('[data-theme="light"]')[cssVar]).toBe(colors[token]);
  });

  it.each(Object.entries(MAP))("dark theme: dark-%s matches --%s", (token, cssVar) => {
    expect(cssVars('[data-theme="dark"]')[cssVar]).toBe(colors[`dark-${token}`]);
  });
});

// U-14: a color named like a font size ("base", "sm", "lg"...) makes text-<size> also set that
// color, which turned typed text dark on the dark theme.
describe("color names", () => {
  it("no theme color shares a name with a Tailwind font size", () => {
    const sizes = ["xs", "sm", "base", "lg", "xl", "2xl", "3xl", "4xl", "5xl", "6xl", "7xl", "8xl", "9xl"];
    const colors = [...css.matchAll(/--color-([\w-]+):/g)].map((m) => m[1]);
    expect(colors.filter((c) => sizes.includes(c!))).toEqual([]);
  });
});
