import { describe, expect, it } from "vitest";

import { overLastStarter, recordLabel } from "./format";

describe("overLastStarter", () => {
  it("labels points over the last starter at his position", () => {
    expect(overLastStarter(6.24, "WR")).toBe("+6.2 over last starting WR");
    expect(overLastStarter(-1.3, "QB")).toBe("−1.3 over last starting QB");
    expect(overLastStarter(2, "DEF")).toBe("+2.0 over last starting DST");
  });

  it("shows nothing when there is no level", () => {
    expect(overLastStarter(null, "WR")).toBeNull();
    expect(overLastStarter(1, null)).toBeNull();
  });
});

describe("recordLabel", () => {
  it("puts an en dash in a record, ties included", () => {
    expect(recordLabel("9-4")).toBe("9–4");
    expect(recordLabel("8-5-1")).toBe("8–5–1");
  });
});
