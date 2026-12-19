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
    expect(lastGames(vaki, 13.3).games.map((g) => g.week)).toEqual([8, 9, 11, 12, 13]);
  });

  it("gives the average and names the week with no game (ADR-128)", () => {
    expect(lastGames(vaki, 13.3).note).toBe("avg 7.9 · no game in week 10");
  });

  it("scales bars so the tallest of the games and the projection fills the chart", () => {
    const { games, projection } = lastGames(vaki, 13.3);
    expect(games.find((g) => g.week === 11)?.height).toBe(1);
    expect(projection).toBeCloseTo(13.3 / 18.4);
  });

  it("has no gap note when the weeks run on", () => {
    expect(lastGames(vaki.slice(0, 3), null).note).toBe("avg 9.5");
  });
});
