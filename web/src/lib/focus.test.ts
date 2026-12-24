import { describe, expect, it } from "vitest";

import { tabTarget } from "./focus";

const items = ["first", "middle", "last"];
const at = (active: string, shift = false) => tabTarget(items, active, "sheet", shift);

describe("tabTarget", () => {
  it("wraps at either end, and from the sheet itself", () => {
    expect(at("last")).toBe("first");
    expect(at("first", true)).toBe("last");
    expect(at("sheet", true)).toBe("last");
  });

  it("leaves a Tab in the middle to the browser", () => {
    expect(at("middle")).toBeNull();
    expect(at("middle", true)).toBeNull();
    expect(at("sheet")).toBeNull();
  });

  it("brings focus back when it has been lost", () => {
    expect(at("body")).toBe("first");
    expect(at("body", true)).toBe("last");
  });

  it("does nothing with nothing to focus", () => {
    expect(tabTarget([], "sheet", "sheet", false)).toBeNull();
  });
});
