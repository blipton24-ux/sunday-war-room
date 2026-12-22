import { describe, expect, it } from "vitest";

import {
  bestAndWorst,
  type Call,
  callTitle,
  guessLines,
  inRangeText,
  lastName,
  pointsLine,
  positionLines,
  rebuiltNote,
  signed,
  weekStrip,
} from "./accuracy";

const call = (over: Partial<Call> = {}): Call => ({
  week: 15,
  player_in: "Tyler Warren",
  player_out: "Ladd McConkey",
  points_in: 12,
  points_out: 4,
  gain: 8,
  source: "replay",
  made: null,
  ...over,
});
const calls = (list: Call[], over = {}) => ({
  right: list.filter((c) => c.gain > 0).length,
  wrong: list.filter((c) => c.gain <= 0).length,
  points: list.reduce((s, c) => s + c.gain, 0),
  pending: 0,
  week_checked: true,
  calls: list,
  ...over,
});
const accuracy = (over = {}) => ({
  league_id: 1,
  model_version: "2.1.0",
  week: 15,
  games_left: 1,
  season_over: false,
  filling_in: false,
  rebuilt_weeks: [],
  calls: calls([call()]),
  in_range: 0.77,
  guess: {
    won: 14,
    lost: 0,
    closer_pct: 10,
    week_miss: 5.2,
    week_guess_miss: 5.3,
    season_miss: 5.4,
    season_guess_miss: 6,
    by_position: { QB: 12 },
  },
  ...over,
});

describe("call wording", () => {
  it("uses last names, without suffixes", () => {
    expect(lastName("Brian Thomas Jr.")).toBe("Thomas");
    expect(lastName("Seattle Seahawks")).toBe("Seahawks");
    expect(callTitle(call())).toBe("Warren over McConkey");
    expect(callTitle(call({ player_out: null }))).toBe("Warren in an empty spot");
  });
  it("signs whole points", () => {
    expect([signed(8.4), signed(-11.2), signed(0.2)]).toEqual(["+8", "−11", "0"]);
  });
  it("says what the calls were worth, won or lost", () => {
    const text = (c: ReturnType<typeof calls>) => {
      const l = pointsLine(c);
      return l && l.lead + l.strong + l.rest;
    };
    expect(text(calls([]))).toBeNull();
    expect(text(calls([call()]))).toBe("That's 8 points if you made it.");
    expect(text(calls([call({ gain: 1 }), call({ gain: -22 })]))).toBe(
      "Making every one would have cost 21 points. Go with your gut for now.",
    );
  });
});

describe("the latest week on the calls poster", () => {
  it("shows its calls, or why there are none", () => {
    expect(weekStrip(accuracy())).toEqual({ calls: [call()], note: null });
    expect(weekStrip(accuracy({ calls: calls([]) })).note).toBe(
      "Week 15: no calls. Your lineup was already our best one.",
    );
  });
  it("never says 'no calls' while one is still to play, or without scores", () => {
    expect(weekStrip(accuracy({ calls: calls([], { pending: 2 }) })).note).toBe("Week 15: 2 calls still to play.");
    expect(weekStrip(accuracy({ calls: calls([], { week_checked: false }) }))).toEqual({ calls: [], note: null });
  });
});

describe("best call", () => {
  it("needs two calls and at least one right", () => {
    expect(bestAndWorst([call()])).toBeNull();
    expect(bestAndWorst([call({ gain: -1 }), call({ gain: -2 })])).toBeNull();
  });
  it("names the worst only when it was wrong", () => {
    const [best, mid, bad] = [call({ gain: 23 }), call({ gain: 2 }), call({ gain: -11 })];
    expect(bestAndWorst([mid, best])).toEqual({ best, worst: null });
    expect(bestAndWorst([mid, bad, best])).toEqual({ best, worst: bad });
  });
});

describe("against the simple guess", () => {
  it("leads with how much closer, and keeps the plain miss", () => {
    expect(guessLines(accuracy())).toMatchObject({
      title: "Our projections beat the simple guess",
      strong: "10% closer",
      small: "Week 15 so far: off by 5.2 points a player, the guess by 5.3. 1 game left.",
    });
    expect(guessLines(accuracy({ season_over: true, games_left: 16 }))?.small).toBe(
      "All season: off by 5.4 points a player, the guess by 6.0.",
    );
  });
  it("changes the headline when we are behind", () => {
    const g = { ...accuracy().guess, closer_pct: -4 };
    expect(guessLines(accuracy({ guess: g }))).toMatchObject({
      title: "Our projections against the simple guess",
      strong: "4% further off",
    });
    expect(guessLines(accuracy({ guess: null }))).toBeNull();
  });
  it("draws only the positions we won and names the rest", () => {
    expect(positionLines({ QB: 12, DEF: 18 })).toMatchObject({ title: "Closer at every position" });
    expect(positionLines({ QB: 3, WR: -4, K: 0, DEF: 9 })).toEqual({
      title: "Closer at 2 of 4 positions",
      bars: [
        { name: "Defenses", pct: 9 },
        { name: "Quarterbacks", pct: 3 },
      ],
      note: "Not ahead of the guess at kickers and receivers.",
    });
  });
});

describe("small print", () => {
  it("rounds the range share to a plain fraction", () => {
    expect([0.75, 0.77, 0.81, 0.68, 0.9].map(inRangeText)).toEqual(["3 in 4", "3 in 4", "4 in 5", "2 in 3", "9 in 10"]);
  });
  it("names the weeks worked out afterwards", () => {
    expect(rebuiltNote([])).toBeNull();
    expect(rebuiltNote([1])).toMatch(/^Week 1 was worked out/);
    expect(rebuiltNote([1, 2, 3, 6])).toMatch(/^Weeks 1 to 3 and 6 were worked out/);
  });
});
