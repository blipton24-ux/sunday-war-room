import { describe, expect, it } from "vitest";

import { filterRows } from "./rankings";

const rows = ["QB", "RB", "WR", "TE", "K", "DEF", "RB"].map((position, i) => ({ id: i, player: { position } }));

describe("filterRows", () => {
  it("keeps the server's order", () => {
    expect(filterRows(rows, "ALL").map((r) => r.id)).toEqual([0, 1, 2, 3, 4, 5, 6]);
  });

  it("flex is running backs, receivers and tight ends", () => {
    expect(filterRows(rows, "FLEX").map((r) => r.id)).toEqual([1, 2, 3, 6]);
  });

  it("one position", () => {
    expect(filterRows(rows, "RB").map((r) => r.id)).toEqual([1, 6]);
    expect(filterRows(rows, "DEF").map((r) => r.id)).toEqual([5]);
  });
});
