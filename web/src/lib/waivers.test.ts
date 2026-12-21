import { describe, expect, it } from "vitest";

import type { Schemas } from "./api/client";
import {
  actionLabel,
  bidText,
  lineFromRef,
  rankText,
  rowLine,
  rulesLine,
  splitWaivers,
  statusText,
  waiverLink,
} from "./waivers";

type Row = Schemas["WaiverPlayer"];
type W = Schemas["WaiversOut"];

const ref = (name: string, position = "RB") => ({
  player_id: name.length,
  name,
  position,
  nfl_team: "DAL",
  headshot_url: null,
  injury_status: null,
});

function row(over: Partial<Row> = {}): Row {
  return {
    player: ref("Jaydon Blue"),
    section: "lineup",
    gain: 9.3,
    gain_per_week: 9.3,
    points_per_week: 14.1,
    over_last_starter: 6.2,
    status: "free_agent",
    on_waivers_until: null,
    drop: ref("Tyler Allgeier"),
    drop_points_per_week: 4.8,
    bid_low: 26,
    bid_high: 44,
    ...over,
  };
}

const waivers = (over: Partial<W> = {}): W => ({
  league_id: 1,
  week: 10,
  horizon: "ros",
  horizon_weeks: [10, 11],
  playoff_weeks: [],
  waiver_kind: "faab",
  faab_budget: 100,
  faab_remaining: 74,
  my_waiver_position: null,
  clear_days: 0,
  players: [],
  ready: true,
  ...over,
});

const noDots = (s: string) => expect(s).not.toMatch(/·|•/);

describe("rulesLine", () => {
  it("says the FAAB left in a sentence", () => {
    expect(rulesLine(waivers())).toBe("$74 of $100 left to bid.");
  });
  it("names the claim place in a priority league", () => {
    expect(rulesLine(waivers({ waiver_kind: "rolling", faab_budget: null, my_waiver_position: 3 }))).toBe(
      "You're 3rd in the claim order.",
    );
  });
  it("adds how long dropped players wait", () => {
    expect(rulesLine(waivers({ clear_days: 2 }))).toBe(
      "$74 of $100 left to bid. Dropped players stay on waivers for 2 days.",
    );
  });
  it("says when a league has no waivers", () => {
    expect(rulesLine(waivers({ waiver_kind: "none", faab_budget: null }))).toBe(
      "No waivers in this league: every free agent can be added now.",
    );
  });
});

describe("row text", () => {
  it("free agent or on waivers", () => {
    expect(statusText(row())).toBe("Free agent, add now");
    expect(statusText(row({ status: "waivers", on_waivers_until: "2026-11-11T14:00:00Z" }))).toMatch(
      /^On waivers until \w{3} \d/,
    );
  });
  it("a lineup row says who to drop and the bid", () => {
    expect(rowLine(row())).toBe("Drop Tyler Allgeier, bid $26–44");
    expect(rowLine(row({ bid_low: null, bid_high: null }))).toBe("Drop Tyler Allgeier, add now");
    expect(rowLine(row({ bid_low: null, bid_high: null, status: "waivers" }))).toBe("Drop Tyler Allgeier, claim");
    expect(rowLine(row({ drop: null, bid_low: 1, bid_high: 1 }))).toBe("Open roster spot, bid $1");
  });
  it("a bench row names the player it replaces and his points", () => {
    expect(rowLine(row({ section: "bench", drop: ref("Cade Otton", "TE"), drop_points_per_week: 2.1 }))).toBe(
      "Replaces Cade Otton (2.1), bid $26–44",
    );
  });
  it("bids show one number when low and high match", () => {
    expect(bidText(row({ bid_low: 1, bid_high: 1 }))).toBe("$1");
    expect(bidText(row({ bid_low: null }))).toBeNull();
  });
  it("never joins words with middle dots (ADR-142)", () => {
    for (const r of [row(), row({ section: "bench" }), row({ drop: null })]) noDots(rowLine(r));
    noDots(rulesLine(waivers({ clear_days: 1 })));
  });
});

describe("the move button", () => {
  it("adds a free agent and claims a player on waivers", () => {
    expect(actionLabel(row(), "sleeper")).toBe("Add on Sleeper");
    expect(actionLabel(row({ status: "waivers" }), "espn")).toBe("Claim on ESPN");
  });
  it("opens the league's free agents on the platform", () => {
    expect(waiverLink({ platform: "sleeper", external_id: "991", season: 2026 })).toBe(
      "https://sleeper.com/leagues/991/players",
    );
    expect(waiverLink({ platform: "espn", external_id: "12345", season: 2026 })).toBe(
      "https://fantasy.espn.com/football/players/add?leagueId=12345&seasonId=2026",
    );
    expect(waiverLink({ platform: "yahoo", external_id: "1", season: 2026 })).toBeNull();
  });
});

describe("splitWaivers", () => {
  it("takes the best lineup add as the call and keeps the sections apart", () => {
    const a = row({ player: ref("A") });
    const b = row({ player: ref("BB") });
    const c = row({ player: ref("CCC"), section: "bench" });
    expect(splitWaivers([a, b, c])).toEqual({ call: a, lineup: [b], bench: [c] });
  });
  it("keeps at most 3 rows in each list, after the call (ADR-145)", () => {
    const many = ["A", "BB", "CCC", "DDDD", "EEEEE"].map((n) => row({ player: ref(n) }));
    const benches = ["F", "GG", "HHH", "IIII"].map((n) => row({ player: ref(n), section: "bench" }));
    const { call, lineup, bench } = splitWaivers([...many, ...benches]);
    expect(call).toBe(many[0]);
    expect(lineup).toEqual(many.slice(1, 4));
    expect(bench).toEqual(benches.slice(0, 3));
  });
  it("falls back to the best bench upgrade when nobody helps the lineup", () => {
    const c = row({ section: "bench" });
    // No add improves the lineup: the best bench upgrade is the call (ADR-153).
    expect(splitWaivers([c])).toEqual({ call: c, lineup: [], bench: [] });
  });
});

describe("lineFromRef", () => {
  it("makes a sheet line from a waiver player until the full line loads", () => {
    const line = lineFromRef(ref("Jaydon Blue"));
    expect(line).toMatchObject({ name: "Jaydon Blue", position: "RB", nfl_team: "DAL", slot: "FA" });
    expect(line.projection).toBeNull();
    expect(line.game_status).toBe("upcoming");
  });
});

describe("rankText", () => {
  it("puts his position rank by the position, as Rankings does (ADR-145)", () => {
    expect(rankText("RB", 12)).toBe("RB12");
    expect(rankText("DEF", 4)).toBe("DST4");
  });
  it("falls back to the position when Rankings does not list him", () => {
    expect(rankText("WR", undefined)).toBe("WR");
  });
});
