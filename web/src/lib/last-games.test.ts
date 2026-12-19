import { describe, expect, it } from "vitest";

import { lastGames } from "./last-games";

// The API sends the newest game first (GET /players/{id}/projection, ADR-128).
const vaki = [
  { week: 13, opponent: "vs CHI", points: 3.0 },
  { week: 12, opponent: "@NYG", points: 7.1 },
  { week: 11, opponent: "vs JAX", points: 18.4 },
  { week: 9, opponent: "@MIN", points: 6.8 },
  { week: 8, opponent: "vs TB", points: 4.2 },
];

describe("lastGames", () => {
  it("puts the games oldest first, as the chart reads left to right", () => {
    expect(lastGames(vaki).games.map((g) => g.week)).toEqual([8, 9, 11, 12, 13]);
  });

  it("gives the average for the dashed line (ADR-145)", () => {
    const g = lastGames(vaki);
    expect(g.average).toBeCloseTo(7.9, 1);
    expect(g.averageHeight).toBeCloseTo(g.average / 18.4);
  });

  it("names the week with no game, without middle dots (ADR-142)", () => {
    expect(lastGames(vaki).note).toBe("No game in week 10");
  });

  it("scales bars so the tallest game fills the chart", () => {
    expect(lastGames(vaki).games.find((g) => g.week === 11)?.height).toBe(1);
  });

  it("has no note when the weeks run on", () => {
    expect(lastGames(vaki.slice(0, 3)).note).toBe("");
  });
});
