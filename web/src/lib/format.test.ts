import { describe, expect, it } from "vitest";

import { overLastStarter } from "./format";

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
