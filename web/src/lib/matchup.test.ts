import { describe, expect, it } from "vitest";

import type { Schemas } from "@/lib/api/client";

import {
  benchOf,
  benchTotals,
  boardScores,
  cellValue,
  gameState,
  needsLine,
  resultLine,
  rowLeader,
  rowSentence,
  shortName,
} from "./matchup";

type Line = Schemas["PlayerLine"];
type Matchup = Schemas["MatchupOut"];

function line(name: string, over: Partial<Line> = {}): Line {
  return {
    player_id: 1, name, position: "WR", slot: "WR", nfl_team: "CIN", headshot_url: null,
    injury_status: null, opponent: "vs PIT", kickoff_at: null, game_status: "upcoming",
    projection: { points: 10 } as Line["projection"], actual_points: null, live_points: null,
    game_detail: null, has_ball: false, remaining_fraction: null, ...over,
  } as Line; // prettier-ignore
}
const live = (name: string, pts: number, detail = "4:12 - 3rd") =>
  line(name, { game_status: "in_progress", live_points: pts, game_detail: detail });
const final = (name: string, pts: number) =>
  line(name, { game_status: "final", actual_points: pts, live_points: pts });
const upcoming = (name: string, proj: number) =>
  line(name, { projection: { points: proj } as Line["projection"] });
const bye = (name: string) => line(name, { game_status: "bye", opponent: null });

function side(name: string, score: number, starters: Line[], bench: Line[] = []) {
  return {
    team_id: 1, name, owner_name: null, avatar_url: null, record: "9-4", score,
    projected_total: score, starters, bench,
  } as Schemas["TeamSide"]; // prettier-ignore
}
function matchup(me: Schemas["TeamSide"], opp: Schemas["TeamSide"] | null): Matchup {
  return {
    league_id: 1, week: 14, as_of: null, model_version: "2.1.0", me, opponent: opp, mine: true,
    outlook: null, unsupported_rules: [], live: false,
  } as Matchup; // prettier-ignore
}

describe("shortName", () => {
  it("abbreviates a player to an initial and last name, and a defense to its nickname", () => {
    expect(shortName({ name: "Jordan Love", position: "QB" })).toBe("J. Love");
    expect(shortName({ name: "Marvin Harrison Jr.", position: "WR" })).toBe("M. Harrison");
    expect(shortName({ name: "Baltimore Ravens", position: "DEF" })).toBe("Ravens");
    expect(shortName({ name: "Cher", position: "WR" })).toBe("Cher");
  });
});

describe("benchOf", () => {
  it("lists bench players but not IR or taxi", () => {
    const s = side("Me", 0, [], [line("A", { slot: "BN" }), line("B", { slot: "IR" }), line("C", { slot: "TAXI" })]);
    expect(benchOf(s).map((p) => p.name)).toEqual(["A"]);
    expect(benchOf(undefined)).toEqual([]);
  });
});

describe("cellValue", () => {
  it("shows points so far with the clock while the game is on", () => {
    expect(cellValue(live("J. Love", 14.2))).toEqual({ kind: "live", value: "14.2", sub: "4:12 - 3rd" });
  });
  it("shows final points with the word Final", () => {
    expect(cellValue(final("J. Chase", 21.4))).toEqual({ kind: "final", value: "21.4", sub: "Final" });
  });
  it("shows the projection and kickoff before the game", () => {
    const c = cellValue(line("B. Irving", { kickoff_at: "2026-12-14T21:25:00Z" }));
    expect(c.kind).toBe("upcoming");
    expect(c.value).toBe("10.0");
    expect(c.sub).toMatch(/^\d{1,2}:\d{2} (am|pm)$/);
  });
  it("says BYE with no number", () => {
    expect(cellValue(bye("T. Kelce"))).toEqual({ kind: "bye", value: "BYE", sub: "" });
  });
  it("copes with a missing player and a missing projection", () => {
    expect(cellValue(undefined)).toEqual({ kind: "empty", value: "", sub: "" });
    expect(cellValue(line("X", { projection: null })).value).toBe("--");
  });
  it("falls back to platform points for a final game with no stored actual", () => {
    expect(cellValue(line("Y", { game_status: "final", live_points: 12.3 })).value).toBe("12.3");
  });
});

describe("rowLeader", () => {
  it("compares projections only when neither has played", () => {
    expect(rowLeader(upcoming("A", 12), upcoming("B", 9))).toBe("a");
    expect(rowLeader(upcoming("A", 9), upcoming("B", 12))).toBe("b");
  });
  it("compares points scored once either game has started: a live 14.2 beats a projected 21.3", () => {
    expect(rowLeader(live("A", 14.2), upcoming("B", 21.3))).toBe("a");
    expect(rowLeader(upcoming("A", 21.3), live("B", 0.4))).toBe("b");
  });
  it("counts a final or live number against a live one", () => {
    expect(rowLeader(final("A", 8.1), live("B", 9.4))).toBe("b");
  });
  it("has no leader on a tie", () => {
    expect(rowLeader(upcoming("A", 10), upcoming("B", 10))).toBeNull();
    expect(rowLeader(live("A", 5), live("B", 5))).toBeNull();
  });
  it("never lets a bye or an empty slot lead", () => {
    expect(rowLeader(bye("A"), upcoming("B", 3))).toBe("b");
    expect(rowLeader(upcoming("A", 3), undefined)).toBe("a");
    expect(rowLeader(bye("A"), bye("B"))).toBeNull();
    expect(rowLeader(undefined, undefined)).toBeNull();
  });
});

describe("gameState", () => {
  it("is live when anyone is playing, final when everyone with a game is done, else null", () => {
    expect(gameState(matchup(side("Me", 0, [live("A", 1)]), side("Opp", 0, [upcoming("B", 5)])))).toBe("live");
    expect(gameState(matchup(side("Me", 0, [final("A", 1), bye("C")]), side("Opp", 0, [final("B", 5)])))).toBe("final");
    expect(gameState(matchup(side("Me", 0, [upcoming("A", 1)]), side("Opp", 0, [upcoming("B", 5)])))).toBeNull();
  });
});

describe("boardScores", () => {
  it("shows projected totals before anything is scored", () => {
    const me = { ...side("Me", 0, [upcoming("A", 9)]), projected_total: 121.4 };
    const opp = { ...side("Opp", 0, [upcoming("B", 9)]), projected_total: 116.8 };
    expect(boardScores(matchup(me, opp))).toEqual({ mine: 121.4, theirs: 116.8, projected: true });
  });
  it("shows points so far once a game is on or a score is posted", () => {
    const me = { ...side("Me", 55.5, [live("A", 5)]), projected_total: 121.4 };
    const opp = { ...side("Opp", 37, [upcoming("B", 9)]), projected_total: 116.8 };
    expect(boardScores(matchup(me, opp))).toEqual({ mine: 55.5, theirs: 37, projected: false });
  });
});

describe("needsLine", () => {
  const done = [final("X", 20), final("Y", 20)];
  const mk = (myLeft: Line[], theirLeft: Line[], mine: number, theirs: number) =>
    matchup(side("Me", mine, [...done, ...myLeft]), side("Opp", theirs, [...done, ...theirLeft]));

  it("names the user's last player when he alone can decide it", () => {
    expect(needsLine(mk([live("Sione Vaki", 2.1, "1st 9:12")], [], 118.3, 126.0))).toEqual({
      text: "Vaki needs 7.7 to win",
      small: "2.1 so far · 1st 9:12",
    });
  });
  it("says what the opponent's last player has to do", () => {
    expect(needsLine(mk([], [upcoming("Isiah Pacheco", 11)], 120, 112.3))?.text).toBe(
      "Pacheco needs 7.7 to beat you",
    );
  });
  it("compares the two when one each is left", () => {
    expect(needsLine(mk([upcoming("Travis Kelce", 9)], [upcoming("Isiah Pacheco", 11)], 100, 104.1))?.text).toBe(
      "Kelce vs Pacheco: you need 4.1 more than him",
    );
    expect(needsLine(mk([upcoming("Travis Kelce", 9)], [upcoming("Isiah Pacheco", 11)], 104.1, 100))?.text).toBe(
      "Kelce vs Pacheco: he needs 4.1 more than you",
    );
    expect(needsLine(mk([upcoming("Travis Kelce", 9)], [upcoming("Isiah Pacheco", 11)], 100, 100))?.text).toBe(
      "Kelce vs Pacheco: all square",
    );
  });
  it("joins two players on one side", () => {
    expect(needsLine(mk([upcoming("Travis Kelce", 9), upcoming("Rice Rashee", 7)], [], 90, 97.7))?.text).toBe(
      "Kelce and Rashee need 7.7 together",
    );
    expect(needsLine(mk([], [upcoming("Isiah Pacheco", 9), upcoming("Jerry Jeudy", 7)], 97.7, 90))?.text).toBe(
      "Pacheco and Jeudy need 7.7 together to beat you",
    );
  });
  it("calls it settled once the side with players left is already ahead", () => {
    expect(needsLine(mk([live("Travis Kelce", 3)], [], 130.3, 128))).toEqual({
      text: "Kelce did it: up 2.3",
      small: "3.0 so far · 4:12 - 3rd",
    });
    expect(needsLine(mk([], [live("Isiah Pacheco", 3)], 128, 130.3))?.text).toBe(
      "Pacheco did it: they're up 2.3",
    );
  });
  it("says all square when the live scores are tied and one side has the players left", () => {
    expect(needsLine(mk([live("Travis Kelce", 3)], [], 100, 100))?.text).toBe("Kelce decides it: all square");
    expect(needsLine(mk([], [upcoming("Isiah Pacheco", 9)], 100, 100))?.text).toBe("Pacheco decides it: all square");
    expect(
      needsLine(mk([upcoming("Travis Kelce", 9), upcoming("Rice Rashee", 7)], [], 100, 100))?.text,
    ).toBe("Kelce and Rashee decide it: all square");
  });
  it("has no line when three or more starters are left, or none", () => {
    expect(needsLine(mk([upcoming("A", 1), upcoming("B", 1)], [upcoming("C", 1)], 100, 100))).toBeNull();
    expect(needsLine(mk([], [], 100, 90))).toBeNull();
  });
  it("does not count a bye as a player left", () => {
    expect(needsLine(mk([bye("Travis Kelce"), live("Sione Vaki", 1)], [], 100, 105))?.text).toBe("Vaki needs 5.0 to win");
  });
  it("has no line without an opponent", () => {
    expect(needsLine(matchup(side("Me", 10, [upcoming("A", 5)]), null))).toBeNull();
  });
});

describe("benchTotals", () => {
  it("adds up points so far once any game has started", () => {
    const m = matchup(
      side("Me", 50, [live("A", 5)], [final("B1", 8), live("B2", 15), upcoming("B3", 7)]),
      side("Opp", 40, [live("C", 5)], [final("D1", 14.5)]),
    );
    expect(benchTotals(m)).toEqual({ mine: 23, theirs: 14.5, projected: false });
  });
  it("adds up projections before kickoff", () => {
    const m = matchup(
      side("Me", 0, [upcoming("A", 5)], [upcoming("B1", 8), upcoming("B2", 6)]),
      side("Opp", 0, [upcoming("C", 5)], [upcoming("D1", 12)]),
    );
    expect(benchTotals(m)).toEqual({ mine: 14, theirs: 12, projected: true });
  });
});

describe("resultLine", () => {
  it("says the win chance while the week is open", () => {
    expect(resultLine("live", 100, 90, 0.61, "Riverside")).toEqual({ main: "61% to win", tone: "plain", other: "Riverside 39%" });
  });
  it("says how much a finished week was won or lost by", () => {
    expect(resultLine("final", 152.4, 84, null, "Riverside")).toEqual({ main: "Won by 68.4", tone: "win", other: null });
    expect(resultLine("final", 80, 92.1, null, "Riverside")).toEqual({ main: "Lost by 12.1", tone: "loss", other: null });
    expect(resultLine("final", 90, 90, null, "Riverside")).toEqual({ main: "Tied", tone: "plain", other: null });
  });
  it("has nothing to say without a win chance", () => {
    expect(resultLine(null, 0, 0, null, "Riverside")).toBeNull();
  });
});

describe("rowSentence", () => {
  it("reads one row for a screen reader", () => {
    expect(rowSentence("RB", live("S. Barkley", 12.4), upcoming("B. Robinson", 17.6))).toBe(
      "RB: S. Barkley 12.4, live, 4:12 - 3rd, against B. Robinson, projected 17.6",
    );
    expect(rowSentence("TE", bye("T. Kelce"), final("G. Kittle", 12))).toBe(
      "TE: T. Kelce on bye, against G. Kittle 12.0, final",
    );
    expect(rowSentence("K", undefined, upcoming("B. Aubrey", 8.8))).toBe(
      "K: no player, against B. Aubrey, projected 8.8",
    );
  });
});
