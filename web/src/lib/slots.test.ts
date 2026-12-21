import { describe, expect, it } from "vitest";

import type { Schemas } from "@/lib/api/client";

import { slotRows } from "./slots";

const p = (name: string, slot: string) => ({ name, slot }) as Schemas["PlayerLine"];
const names = (rows: ReturnType<typeof slotRows>) => rows.map((r) => `${r.slot} ${r.player?.name ?? "-"}`);

describe("slotRows", () => {
  it("leaves a gap in the empty slot and keeps everyone else in his own", () => {
    const rows = slotRows(["QB", "RB", "RB", "K", "DEF"], [p("A", "QB"), p("B", "RB"), p("D", "DEF")]);
    expect(names(rows)).toEqual(["QB A", "RB B", "RB -", "K -", "DEF D"]);
  });
  it("is just the starters when every slot is filled, in the order given", () => {
    expect(names(slotRows(["RB", "RB"], [p("A", "RB"), p("B", "RB")]))).toEqual(["RB A", "RB B"]);
  });
  it("fits any league: three flexes with the middle of the lineup empty", () => {
    const slots = ["QB", "WR", "FLEX", "FLEX", "FLEX", "SUPER_FLEX", "DEF"];
    const rows = slotRows(slots, [p("A", "QB"), p("B", "FLEX"), p("C", "FLEX"), p("D", "SUPER_FLEX")]);
    expect(names(rows)).toEqual(["QB A", "WR -", "FLEX B", "FLEX C", "FLEX -", "SUPER_FLEX D", "DEF -"]);
  });
  it("never drops a starter in a slot the league doesn't list", () => {
    expect(names(slotRows(["QB"], [p("A", "QB"), p("X", "OP")]))).toEqual(["QB A", "OP X"]);
  });
});
