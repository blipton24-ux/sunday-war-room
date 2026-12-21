import { describe, expect, it } from "vitest";

import { opponentLabel, seasonGrid, usageTiles } from "./player-season";

const g = (week: number, points: number) => ({ week, opponent: "CHI", points });

describe("seasonGrid", () => {
  const kinds = (s: ReturnType<typeof seasonGrid>) => s.cells.map((c) => c.kind);
  const up = (week: number, opponent: string | null, matchup: "easy" | "fair" | "tough" | null = null) => ({
    week,
    opponent,
    home: false,
    points: 12.5,
    matchup,
  });

  it("always has 18 squares: games, his bye and weeks he missed, then the weeks to come (ADR-152)", () => {
    const s = seasonGrid([g(1, 10), g(2, 30), g(4, 5), g(5, 20)], 3, 7, 6, [up(7, "MIN", "tough"), up(8, null)]);
    expect(s.cells).toHaveLength(18);
    expect(kinds(s).slice(0, 9)).toEqual(["game", "game", "bye", "game", "game", "out", "next", "bye", "none"]);
    expect(s.cells[6]).toMatchObject({ opponent: "@MIN", points: 12.5, matchup: "tough", current: true });
  });

  it("shows nothing for weeks whose stats aren't loaded yet or before his first game", () => {
    expect(kinds(seasonGrid([g(1, 10), g(2, 12)], null, 5, 2)).slice(0, 4)).toEqual(["game", "game", "none", "none"]);
    expect(kinds(seasonGrid([g(3, 10)], null, 5, 4)).slice(0, 4)).toEqual(["none", "none", "game", "out"]);
  });

  it("shades bigger games darker in four steps", () => {
    const s = seasonGrid([g(1, 2), g(2, 12), g(3, 18), g(4, 30)], null, 5);
    expect(s.cells.slice(0, 4).map((c) => c.level)).toEqual([0, 1, 2, 3]);
  });

  it("turns this week's square into a played one once his game starts", () => {
    const s = seasonGrid([g(1, 10)], null, 2, 1, [up(2, "MIN", "tough"), up(3, "GB", "easy")], 20);
    expect(s.cells[1]).toMatchObject({ kind: "game", points: 20, opponent: "@MIN", level: 3, current: true });
    expect(s.cells[2]).toMatchObject({ kind: "next", matchup: "easy" });
    expect(seasonGrid([g(1, 10)], null, 2, 1, [up(2, "MIN", "tough")]).cells[1]?.kind).toBe("next");
  });

  it("totals his games, points and points a game", () => {
    expect(seasonGrid([g(1, 10), g(2, 20.5)], null, 3).totals).toEqual({ games: 2, points: 30.5, perGame: 15.25 });
    expect(seasonGrid([], null, 1).totals).toEqual({ games: 0, points: 0, perGame: 0 });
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
