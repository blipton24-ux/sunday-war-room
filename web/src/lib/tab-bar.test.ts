import { describe, expect, it } from "vitest";

import { selectedTab } from "./tab-bar";

const TABS = ["/", "/lineup", "/matchup"];
const MORE = ["/rankings", "/waivers"];
const at = (path: string, moreOpen = false) => selectedTab(path, TABS, MORE, moreOpen);

describe("selectedTab", () => {
  it("is the tab for the screen; Home only on the exact path", () => {
    expect(at("/")).toBe(0);
    expect(at("/lineup")).toBe(1);
    expect(at("/matchup")).toBe(2);
  });

  it("is More (after the last tab) on a screen that lives under More", () => {
    expect(at("/waivers")).toBe(3);
  });

  it("is only More while its sheet is open", () => {
    expect(at("/lineup", true)).toBe(3);
  });

  it("is nothing on a screen with neither", () => {
    expect(at("/chat")).toBe(-1);
  });
});
