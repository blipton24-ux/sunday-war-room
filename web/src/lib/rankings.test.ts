import { describe, expect, it } from "vitest";

import { filterRows, groupByTier, normalize, ownerRows, searchRows, tierOfValue, tiers, weekNumber } from "./rankings";

const rows = ["QB", "RB", "WR", "TE", "K", "DEF", "RB"].map((position, i) => ({
  id: i,
  player: { position },
}));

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

const ranked = (id: number, value: number | null, name = `P${id}`, owner: string | null = null, mine = false) => ({
  player: { player_id: id, name },
  value,
  team_name: owner,
  is_mine: mine,
});

describe("ownerRows", () => {
  const list = [ranked(1, 90, "A", "Riverside"), ranked(2, 80, "B", "Mine", true), ranked(3, 70, "C")];
  it("my team, free agents or everyone (ADR-147)", () => {
    expect(ownerRows(list, "mine").map((r) => r.player.player_id)).toEqual([2]);
    expect(ownerRows(list, "free").map((r) => r.player.player_id)).toEqual([3]);
    expect(ownerRows(list, "all")).toHaveLength(3);
  });
});

describe("searchRows", () => {
  const list = [ranked(1, 90, "Kyle Pitts"), ranked(2, 80, "José Ramírez"), ranked(3, 70, "Jahmyr Gibbs")];
  it("finds names containing the text, ignoring case and accents (ADR-148)", () => {
    expect(searchRows(list, "PITTS").map((r) => r.player.player_id)).toEqual([1]);
    expect(searchRows(list, "jose").map((r) => r.player.player_id)).toEqual([2]);
    expect(searchRows(list, "  ")).toHaveLength(3);
    expect(searchRows(list, "zzz")).toEqual([]);
    expect(normalize(" Ámon-Ra ")).toBe("amon-ra");
  });
});

describe("tiers", () => {
  it("puts players in 10-point value bands (ADR-152)", () => {
    const list = [
      ranked(1, 100),
      ranked(2, 97),
      ranked(3, 86),
      ranked(4, 80),
      ranked(5, 79),
      ranked(6, null),
      ranked(7, 3),
    ];
    const t = tiers(list);
    expect([1, 2, 3, 4, 5, 7].map((id) => t.get(id))).toEqual([1, 1, 2, 2, 3, 10]);
    expect(t.has(6)).toBe(false);
    expect([90, 89, 0].map(tierOfValue)).toEqual([1, 2, 10]);
  });

  it("a row with no value joins the tier above it instead of splitting it (review fix)", () => {
    const list = [ranked(1, 95), ranked(2, null), ranked(3, 91), ranked(4, 85)];
    const groups = groupByTier(list, tiers(list));
    expect(groups.map((g) => [g.tier, g.rows.map((r) => r.player.player_id)])).toEqual([
      [1, [1, 2, 3]],
      [2, [4]],
    ]);
  });

  it("groups consecutive rows of a filtered list by their league-wide tier", () => {
    const list = [ranked(1, 100), ranked(2, 88), ranked(3, 86), ranked(5, 79)];
    const t = tiers(list);
    const groups = groupByTier([list[0]!, list[2]!, list[3]!], t);
    expect(groups.map((g) => [g.tier, g.rows.map((r) => r.player.player_id)])).toEqual([
      [1, [1]],
      [2, [3]],
      [3, [5]],
    ]);
  });
});

describe("weekNumber", () => {
  const row = (scored: number | null, game_state: "upcoming" | "live" | "final" | null) => ({
    points_per_week: 14.2,
    scored,
    game_state,
  });

  it("before kickoff: the projection, labelled proj", () => {
    expect(weekNumber(row(null, "upcoming"))).toEqual({ points: 14.2, word: "proj" });
    expect(weekNumber(row(null, null))).toEqual({ points: 14.2, word: "proj" });
  });

  it("live: points so far", () => {
    expect(weekNumber(row(6.4, "live"))).toEqual({ points: 6.4, word: "so far" });
  });

  it("final: points scored, zero included", () => {
    expect(weekNumber(row(21.5, "final"))).toEqual({ points: 21.5, word: "scored" });
    expect(weekNumber(row(0, "final"))).toEqual({ points: 0, word: "scored" });
  });

  it("a started game with nothing scored yet keeps the projection", () => {
    expect(weekNumber(row(null, "live"))).toEqual({ points: 14.2, word: "proj" });
    expect(weekNumber(row(null, "final"))).toEqual({ points: 14.2, word: "proj" });
  });
});
