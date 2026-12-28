/**
 * DESIGN.md holds the design tokens (ADR-103); src/app/globals.css must use the same values.
 * If this fails, change DESIGN.md and globals.css together.
 */
import { readdirSync, readFileSync } from "node:fs";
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

// ADR-172: the one glass surface, the phone's floating tab bar.
describe("glass tab bar", () => {
  /** The `glass:` map from DESIGN.md's front matter. */
  const glass = Object.fromEntries(
    [
      ...(
        design
          .split(/^---$/m)[1]
          ?.split(/^glass:\s*$/m)[1]
          ?.split(/^\S/m)[0] ?? ""
      ).matchAll(/^\s+([\w-]+):\s*"?([^"\r\n]+)"?/gm),
    ].map((m) => [m[1]!, m[2]!]),
  );
  const themeValue = (theme: string, name: string) => {
    const start = css.indexOf(`[data-theme="${theme}"] {`);
    const body = css.slice(start, css.indexOf("}", start));
    return new RegExp(`--${name}:\\s*([^;]+);`).exec(body)?.[1];
  };

  it.each([
    ["light", ""],
    ["dark", "dark-"],
  ])("%s theme: tint, edge and shine match DESIGN.md", (theme, prefix) => {
    for (const [token, cssVar] of [
      ["tint", "glass"],
      ["edge", "glass-edge"],
      ["shine", "glass-shine"],
    ]) {
      expect(glass[prefix + token], prefix + token).toBeDefined();
      expect(themeValue(theme, cssVar!)).toBe(glass[prefix + token!]);
    }
  });

  it("blurs as DESIGN.md says, with the prefix Safari needs", () => {
    const filter = `blur(${glass.blur}) saturate(${glass.saturate})`;
    expect(css).toContain(`-webkit-backdrop-filter: ${filter};`);
    expect(css).toMatch(new RegExp(`(?<!-)backdrop-filter: blur\\(${glass.blur}\\) saturate\\(${glass.saturate}\\);`));
  });

  // Blur and saturation keep what is behind between black and white, so those two are the worst
  // the labels can ever sit on.
  const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const luminance = (c: number[]) => {
    const [r, g, b] = c.map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
  };
  const contrast = (a: number[], b: number[]) => {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi! + 0.05) / (lo! + 0.05);
  };

  it.each(["light", "dark"])("%s theme: labels pass AA and the focus ring 3:1 over black and white", (theme) => {
    const [r, g, b, a] = (themeValue(theme, "glass") ?? "").match(/[\d.]+/g)!.map(Number);
    const vars = cssVars(`[data-theme="${theme}"]`);
    for (const behind of [0, 255]) {
      const bg = [r!, g!, b!].map((v) => v * a! + behind * (1 - a!));
      expect(contrast(rgb(vars["ink-mid"]!), bg), `label over ${behind}`).toBeGreaterThanOrEqual(4.5);
      expect(contrast(rgb(vars["ink-hi"]!), bg), `focus ring over ${behind}`).toBeGreaterThanOrEqual(3);
      expect(contrast(rgb(vars.accent!), bg), `selected tab's ring over ${behind}`).toBeGreaterThanOrEqual(3);
    }
    expect(contrast(rgb(vars["on-brand"]!), rgb(vars.brand!)), "selected tab").toBeGreaterThanOrEqual(4.5);
  });

  it("is solid without blur, for reduced transparency, for more contrast and in forced colors", () => {
    for (const query of [
      "@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))",
      "@media (prefers-reduced-transparency: reduce), (prefers-contrast: more)",
      "@media (forced-colors: active)",
    ]) {
      const start = css.indexOf(query);
      expect(start, query).toBeGreaterThan(-1);
      expect(css.slice(start, start + 300), query).toMatch(/background: (var\(--raised\)|Canvas);/);
    }
  });

  it("is used by the tab bar and nothing else", () => {
    const src = fileURLToPath(new URL("..", import.meta.url));
    const users = (readdirSync(src, { recursive: true }) as string[])
      .filter((f) => f.endsWith(".tsx") && /className=[^\n]*[" ]glass[" ]/.test(readFileSync(`${src}/${f}`, "utf-8")))
      .map((f) => f.replaceAll("\\", "/"));
    expect(users).toEqual(["components/shell/nav.tsx"]);
  });
});
