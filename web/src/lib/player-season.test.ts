import { describe, expect, it } from "vitest";

import { opponentLabel, seasonGrid, usageTiles } from "./player-season";

const g = (week: number, points: number) => ({ week, opponent: "CHI", points });

describe("seasonGrid", () => {
  it("has one square for every week before this one: games, his bye and weeks he missed", () => {
    const s = seasonGrid([g(1, 10), g(2, 30), g(4, 5), g(5, 20)], 3, 7);
    expect(s.cells.map((c) => c.kind)).toEqual(["game", "game", "bye", "game", "game", "out"]);
    expect(s.cells.map((c) => c.week)).toEqual([1, 2, 3, 4, 5, 6]);
  });

  it("leaves out weeks whose stats aren't loaded yet instead of calling them missed", () => {
    const s = seasonGrid([g(1, 10), g(2, 12)], null, 5, 2);
    expect(s.cells.map((c) => c.week)).toEqual([1, 2]);
    expect(seasonGrid([g(1, 10)], 3, 5, 2).cells.map((c) => c.kind)).toEqual(["game", "out", "bye"]);
  });

  it("shades bigger games darker in four steps and marks his best week", () => {
    const s = seasonGrid([g(1, 2), g(2, 12), g(3, 18), g(4, 30)], null, 5);
    expect(s.cells.map((c) => c.level)).toEqual([0, 1, 2, 3]);
    expect(s.cells.map((c) => c.best)).toEqual([false, false, false, true]);
  });

  it("totals his games, points and points a game", () => {
    expect(seasonGrid([g(1, 10), g(2, 20.5)], null, 3).totals).toEqual({ games: 2, points: 30.5, perGame: 15.25 });
    expect(seasonGrid([], null, 1)).toEqual({ cells: [], totals: { games: 0, points: 0, perGame: 0 } });
  });
});

describe("opponentLabel", () => {
  it("writes away games with @ and a bye as Bye", () => {
    expect(opponentLabel({ opponent: "CHI", home: true })).toBe("CHI");
    expect(opponentLabel({ opponent: "MIN", home: false })).toBe("@MIN");
    expect(opponentLabel({ opponent: null, home: null })).toBe("Bye");
  });
});

describe("usageTiles", () => {
  it("names each stat, shows snaps as a percent and the change from his season", () => {
    const t = usageTiles([
      { key: "snaps", recent: 0.68, season: 0.61 },
      { key: "targets", recent: 4.1, season: 4.7 },
    ]);
    expect(t).toEqual([
      { key: "snaps", label: "Snaps", value: "68%", change: 7, changeText: "7", fill: 0.68 },
      { key: "targets", label: "Targets a game", value: "4.1", change: -0.6, changeText: "0.6", fill: 4.1 / 12 },
    ]);
  });
});
