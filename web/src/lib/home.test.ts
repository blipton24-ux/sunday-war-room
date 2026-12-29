import { describe, expect, it } from "vitest";

import {
  gauges,
  leagueHeading,
  newsSub,
  tradeSub,
  waiverSub,
  locksToday,
  ordinal,
  otherLeagueLine,
  phoneOrder,
  recapLine,
  swapReason,
} from "./home";

const g: Parameters<typeof gauges>[0] = {
  lineup_best: 7,
  lineup_slots: 9,
  strength_rank: 2,
  teams: 12,
  wins: 6,
  losses: 3,
  ties: 0,
  place: 2,
  playoff_teams: 6,
  odds: null,
};

describe("phoneOrder (ADR-121)", () => {
  it("Sunday: lineup first, urgent other leagues next, recap last", () => {
    expect(phoneOrder({ recapDay: false, otherUrgent: true })).toEqual([
      "gauges", "now", "others", "improve", "news", "recap",
    ]);
    expect(phoneOrder({ recapDay: false, otherUrgent: false })).toEqual([
      "gauges", "now", "improve", "news", "recap", "others",
    ]);
  });
  it("Monday and Tuesday: last week and improving the team come first", () => {
    expect(phoneOrder({ recapDay: true, otherUrgent: false })).toEqual([
      "gauges", "now", "recap", "improve", "news", "others",
    ]);
  });
});

describe("gauges", () => {
  it("counts lineup slots, ranks strength and marks the playoff cut", () => {
    const [lineup, strength, playoffs] = gauges(g);
    expect(lineup).toMatchObject({ value: "7/9", caption: "2 swaps to make", tone: "warn" });
    expect(lineup.fill).toBeCloseTo(7 / 9);
    expect(strength).toMatchObject({ value: "2nd", caption: "rest of season" });
    expect(strength.fill).toBeCloseTo(11 / 12);
    expect(playoffs).toMatchObject({ title: "Playoff odds", value: "–", caption: "6–3, not ready yet" });
  });
  it("a set lineup is green, one swap is singular, and unknowns show a dash", () => {
    expect(gauges({ ...g, lineup_best: 9 })[0]).toMatchObject({ value: "9/9", caption: "all set", tone: "good" });
    expect(gauges({ ...g, lineup_best: 8 })[0].caption).toBe("1 swap to make");
    const [lineup, strength, playoffs] = gauges({
      ...g, lineup_best: null, strength_rank: null, playoff_teams: null, ties: 1,
    });
    expect(lineup).toMatchObject({ value: "–", fill: 0 });
    expect(strength).toMatchObject({ value: "–", fill: 0 });
    expect(playoffs).toMatchObject({ value: "–", caption: "6–3–1, not ready yet", tick: null });
  });
});

describe("the odds dial (ADR-178, ADR-179)", () => {
  const none = { playoffs: null, title: null, in_playoffs: false, result: null, out_round: null, reason: null, off_season: false };
  const third = (odds: Partial<NonNullable<(typeof g)["odds"]>> | null, over: Partial<typeof g> = {}) =>
    gauges({ ...g, ...over, odds: odds && { ...none, ...odds } })[2];

  it("before the season: a dashed arc and no record to lean on", () => {
    expect(third({ playoffs: 0.52, title: 0.09 }, { wins: 0, losses: 0 })).toMatchObject({
      title: "Playoff odds",
      value: "52%",
      soft: true,
      caption: "0–0, too early",
      label: "Playoff odds: 52%. No games yet. Everyone is close to even.",
    });
  });
  it("mid-season: whole percentages with the record beneath", () => {
    const d = third({ playoffs: 0.5849, title: 0.1 });
    expect(d).toMatchObject({ value: "58%", over: undefined, soft: false, caption: "record 6–3", trophy: false });
    expect(d.fill).toBeCloseTo(0.5849);
    expect(d.label).toBe("Playoff odds: 58%. Record 6–3. Top 6 make it.");
  });
  it("never claims certainty", () => {
    expect(third({ playoffs: 1 })).toMatchObject({ over: "over", value: "99%", fill: 1 });
    expect(third({ playoffs: 0.991 })).toMatchObject({ over: "over", value: "99%" });
    expect(third({ playoffs: 0.99 })).toMatchObject({ over: undefined, value: "99%" });
    expect(third({ playoffs: 0 })).toMatchObject({ over: "under", value: "1%" });
    expect(third({ playoffs: 0 }).label).toBe("Playoff odds: under 1%. Record 6–3. Top 6 make it.");
    expect(third({ playoffs: 0.01 })).toMatchObject({ over: undefined, value: "1%" });
  });
  it("in the playoffs it turns to title odds, with a trophy", () => {
    expect(third({ playoffs: 1, title: 0.31, in_playoffs: true })).toMatchObject({
      title: "Title odds",
      value: "31%",
      trophy: true,
      caption: "record 6–3",
      label: "Title odds: 31%. You're in the playoffs. Record 6–3.",
    });
  });
  it("out is out: knocked out, or never in", () => {
    expect(third({ playoffs: 1, title: 0, in_playoffs: true, result: "knocked", out_round: 1 })).toMatchObject({
      title: "Title odds",
      value: "Out",
      fill: 0,
      trophy: true,
      caption: "knocked out, 6–3",
      label: "Title odds: out. Knocked out in round 1. Record 6–3.",
    });
    expect(third({ playoffs: 0, title: 0, in_playoffs: true, result: "missed" })).toMatchObject({
      title: "Playoff odds",
      value: "Out",
      trophy: false,
      caption: "missed, 6–3",
      label: "Playoff odds: out. You missed the playoffs. Record 6–3.",
    });
  });
  it("an unsupported league keeps the record and says why", () => {
    const d = third({ reason: "we don't support this league's home team bonus yet" });
    expect(d).toMatchObject({
      title: "Playoffs",
      value: "6–3",
      caption: "top 6 make it",
      note: "No odds: we don't support this league's home team bonus yet.",
      label: "Playoffs: 6–3, top 6 make it. No odds: we don't support this league's home team bonus yet.",
    });
    expect(d.tick).toBeCloseTo(6.5 / 12);
    expect(third({ reason: "x" }, { playoff_teams: null }).caption).toBe("2nd of 12");
  });
  it("a champion is named, not given odds", () => {
    expect(third({ playoffs: 1, title: 1, in_playoffs: true, result: "champion" })).toMatchObject({
      title: "Title odds",
      value: "Champion",
      over: undefined,
      fill: 1,
      trophy: true,
      caption: "record 6–3",
      label: "Title odds: Champion. You won the title. Record 6–3.",
    });
  });
  it("a settled result shows even when the odds were refused", () => {
    const d = third({ in_playoffs: true, result: "knocked", out_round: 2, reason: "x" });
    expect(d).toMatchObject({ title: "Title odds", value: "Out", note: undefined });
  });
  it("after the season, with no result, it is just the record", () => {
    expect(third({ off_season: true })).toMatchObject({
      title: "Playoffs",
      value: "6–3",
      caption: "top 6 make it",
      note: undefined,
      label: "Playoffs: 6–3, top 6 make it.",
    });
  });
  it("in the playoffs with nothing saved it already says title odds", () => {
    expect(third({ in_playoffs: true })).toMatchObject({ title: "Title odds", value: "–", trophy: true });
  });
  it("not calculated yet", () => {
    expect(third(null)).toMatchObject({
      title: "Playoff odds",
      value: "–",
      fill: 0,
      caption: "6–3, not ready yet",
      label: "Playoff odds: not calculated yet. Odds show once they can be worked out. Record 6–3.",
    });
  });
});

describe("leagueHeading", () => {
  const odds = { playoffs: 1, title: 0.3, in_playoffs: true, result: null, out_round: null, reason: null, off_season: false };
  it("says playoffs only while the team is, or was, in them", () => {
    expect(leagueHeading("Sunday", odds)).toBe("Sunday, playoffs");
    expect(leagueHeading("Sunday", { ...odds, result: "knocked" })).toBe("Sunday, playoffs");
    expect(leagueHeading("Sunday", { ...odds, result: "missed" })).toBe("Sunday");
    expect(leagueHeading("Sunday", { ...odds, in_playoffs: false })).toBe("Sunday");
    expect(leagueHeading("Sunday", null)).toBe("Sunday");
    expect(leagueHeading("Sunday", { ...odds, result: "champion", off_season: true })).toBe(
      "Sunday",
    );
  });
});

describe("words", () => {
  it("ordinals", () => {
    expect([1, 2, 3, 4, 11, 12, 13, 21, 22].map(ordinal)).toEqual([
      "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd",
    ]);
  });
  it("why a swap helps", () => {
    expect(swapReason({ name: "Keenan Allen", game_status: "bye", injury_status: null })).toBe("Allen is on bye");
    expect(swapReason({ name: "Keenan Allen", game_status: "upcoming", injury_status: "Out" })).toBe("Allen is out");
    expect(swapReason({ name: "Keenan Allen", game_status: "upcoming", injury_status: null })).toBeNull();
    expect(swapReason(null)).toBe("Fills an empty spot");
  });
  it("a swap locks today only when a game in it starts later today", () => {
    const now = new Date(2026, 11, 13, 11, 5);
    const at = (h: number, d = 13) => new Date(2026, 11, d, h, 0).toISOString();
    expect(locksToday([at(13), at(16)], now)).toBe(at(13));
    expect(locksToday([at(10), null], now)).toBeNull(); // already started
    expect(locksToday([at(20, 14)], now)).toBeNull(); // tomorrow
  });
  it("last week's recap line", () => {
    const base = {
      week: 8, my_score: 142.6, opponent_score: 118, result: "won" as const,
      call_started: null, call_over: null, call_gain: null, top_player: null, top_points: null,
    };
    const ref = (name: string) => ({
      player_id: 1, name, position: "QB", nfl_team: "GB", headshot_url: null, injury_status: null,
    });
    expect(recapLine({ ...base, call_started: ref("Tucker Flowers"), call_over: ref("Jaylen Vaki"), call_gain: 9.2 }))
      .toBe("Best call: starting Flowers over Vaki (+9.2)");
    expect(recapLine({ ...base, top_player: ref("Jordan Love"), top_points: 60.4 })).toBe("Top scorer: Love (60.4)");
    expect(recapLine(base)).toBeNull();
  });
});

describe("otherLeagueLine", () => {
  const base = {
    league_id: 2, name: "Office League", week: 9, problem: null, gauges: null, swaps: [],
    questionable: [], waiver: null, trade: null, news: [], recap: null, due_today: false,
  };
  it("says what is waiting, with a status color", () => {
    expect(otherLeagueLine(base)).toEqual({ text: "you're set", tone: "good" });
    expect(otherLeagueLine({ ...base, problem: "credentials_expired" })).toEqual({
      text: "reconnect ESPN", tone: "bad",
    });
    expect(otherLeagueLine({ ...base, problem: "espn_disconnected" })).toEqual({
      text: "ESPN disconnected", tone: "bad",
    });
    expect(otherLeagueLine({ ...base, swaps: [{}, {}] as never })).toEqual({
      text: "2 swaps to make", tone: "warn",
    });
    expect(otherLeagueLine({ ...base, trade: {} as never })).toEqual({ text: "1 thing to look at", tone: "warn" });
  });
});

describe("Home lines are sentences, never joined with middle dots (ADR-142)", () => {
  const blue = { name: "Jaydon Blue" };
  it("the waiver tip names the gain, who goes and the bid", () => {
    const w = { gain_per_week: 9.3, drop: { name: "Tyler Allgeier" }, bid_low: 26, bid_high: 44 };
    expect(waiverSub(w as never)).toBe("Adds 9.3 a week to your lineup. Drop Allgeier, bid $26–44.");
    expect(waiverSub({ ...w, drop: null, bid_low: null, bid_high: null } as never)).toBe(
      "Adds 9.3 a week to your lineup.",
    );
    expect(waiverSub({ ...w, bid_low: 1, bid_high: 1 } as never)).toBe(
      "Adds 9.3 a week to your lineup. Drop Allgeier, bid $1.",
    );
    expect(blue.name).toBeTruthy();
  });
  it("the trade idea names the other team and the gain", () => {
    expect(tradeSub({ other_team_name: "Team 11", my_change_per_week: 1.3 } as never)).toBe(
      "With Team 11, adds 1.3 a week for you.",
    );
  });
  it("news says who and where it is from", () => {
    const now = new Date("2026-12-17T12:00:00Z");
    expect(newsSub({ name: "Barkley" }, "2026-12-17T09:00:00Z", now)).toBe("Barkley, reported by Rotowire 3h ago");
  });
  it("another league's questionable player and time use a comma", () => {
    const l = {
      problem: null,
      swaps: [],
      questionable: [{ status_due: "2026-12-17T16:30:00Z", player: { name: "Mark Andrews" }, status: "Questionable" }],
      waiver: null,
      trade: null,
    };
    expect(otherLeagueLine(l as never, new Date("2026-12-17T15:00:00Z")).text).not.toMatch(/·/);
  });
});
