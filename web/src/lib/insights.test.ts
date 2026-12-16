import { describe, expect, it } from "vitest";

import type { Schemas } from "@/lib/api/client";

import { f1, initials, lastName, timeAgo } from "./format";
import { bestPoints, explanation, headlinePoints, headsUp, injuryLabel, matchupStatus, topPerformers, vibe } from "./insights";
import { tint } from "./teams";

type Line = Schemas["PlayerLine"];

function line(over: Partial<Line> & Pick<Line, "player_id" | "name">): Line {
  return {
    position: "WR",
    nfl_team: "DET",
    headshot_url: null,
    slot: "WR",
    injury_status: null,
    opponent: "@GB",
    kickoff_at: null,
    game_status: "upcoming",
    projection: {
      points: 12,
      p10: 5,
      p50: 11,
      p90: 21,
      frozen: false,
      computed_at: "2026-11-05T12:00:00Z",
      model_version: "1.0.0",
    },
    actual_points: null,
    has_ball: false,
    ...over,
  };
}

function lineup(starters: Line[], swaps: Schemas["SwapOut"][] = []): Schemas["LineupOut"] {
  return {
    league_id: 1, week: 10, as_of: null, model_version: "1.0.0", starters, bench: [], optimal: [],
    swaps, moves: [], questionable: [], current_points: 0, optimal_points: 0,
    win_probability_current: null, win_probability_optimal: null,
  }; // prettier-ignore
}

describe("injuryLabel", () => {
  it("shows the chance he plays when model 2.0.0 knows it", () => {
    expect(injuryLabel("Questionable", 0.64)).toBe("Q · 64%");
    expect(injuryLabel("Doubtful", 0.012)).toBe("D · 1%");
  });
  it("shows only the letter without a chance, or when he is ruled out", () => {
    expect(injuryLabel("Questionable", null)).toBe("Q");
    expect(injuryLabel("Questionable", undefined)).toBe("Q");
    expect(injuryLabel("Out", 0)).toBe("O");
    expect(injuryLabel("IR", 0)).toBe("I");
  });
  it("shows nothing for a healthy player", () => {
    expect(injuryLabel(null, 1)).toBeNull();
    expect(injuryLabel("", null)).toBeNull();
  });
});

describe("format", () => {
  it("formats points, initials, names and ages", () => {
    expect(f1(12.345)).toBe("12.3");
    expect(f1(null)).toBe("--");
    expect(initials("Amon-Ra St. Brown")).toBe("AB");
    expect(initials("Steelers")).toBe("ST");
    expect(lastName("Kenneth Walker III")).toBe("Walker");
    expect(lastName("Jauan Jennings")).toBe("Jennings");
    const now = new Date("2026-11-09T12:00:00Z");
    expect(timeAgo("2026-11-09T11:57:00Z", now)).toBe("3m ago");
    expect(timeAgo("2026-11-09T09:00:00Z", now)).toBe("3h ago");
    expect(timeAgo(null, now)).toBe("never");
    expect(tint("#2F6BDB", 0.25)).toBe("#2F6BDB40");
  });
});

describe("player numbers", () => {
  it("shows the projection range before kickoff and the actual after", () => {
    expect(headlinePoints(line({ player_id: 1, name: "A" }))).toEqual({ main: "12.0", sub: "5.0–21.0" });
    expect(headlinePoints(line({ player_id: 1, name: "A", game_status: "final", actual_points: 26.3 })))
      .toEqual({ main: "26.3", sub: "proj 12.0" });
    expect(headlinePoints(line({ player_id: 1, name: "A", game_status: "bye", projection: null })).sub)
      .toBe("on bye");
  }); // prettier-ignore

  it("labels booms and busts only for finished games", () => {
    expect(vibe(line({ player_id: 1, name: "A" }))).toBeNull();
    expect(vibe(line({ player_id: 1, name: "A", game_status: "final", actual_points: 25 }))).toBe("boom");
    expect(vibe(line({ player_id: 1, name: "A", game_status: "final", actual_points: 3 }))).toBe("bust");
  });
});

describe("matchupStatus", () => {
  it.each([
    [0.9, "Cruising"],
    [0.6, "Ahead"],
    [0.5, "Coin flip"],
    [0.3, "Behind"],
    [0.1, "Long shot"],
  ])("%f -> %s", (p, label) => {
    expect(matchupStatus(p).label).toBe(label);
  });
});

describe("headsUp", () => {
  it("puts problems first and names the best replacement", () => {
    const bye = line({ player_id: 1, name: "Jordan Addison", slot: "FLEX", game_status: "bye", projection: null });
    const q = line({ player_id: 2, name: "Isiah Pacheco", position: "RB", injury_status: "Questionable" });
    const boom = line({ player_id: 3, name: "Amon-Ra St. Brown", game_status: "final", actual_points: 26.3 });
    const jennings = line({ player_id: 9, name: "Jauan Jennings", slot: "BN" });
    const alerts = headsUp(lineup([boom, q, bye], [{ slot: "FLEX", player_in: jennings, player_out: bye, gain: 12 }]));
    expect(alerts.map((a) => a.key)).toEqual(["bye-1", "q-2", "boom-3"]);
    expect(alerts[0]!.title).toBe("Jordan Addison is on bye in your FLEX");
    expect(alerts[0]!.detail).toContain("Jauan Jennings (12.0 proj)");
    expect(alerts[2]!.title).toBe("Brown boomed");
  }); // prettier-ignore

  it("says nothing about a healthy, upcoming lineup", () => {
    expect(headsUp(lineup([line({ player_id: 1, name: "A" })]))).toEqual([]);
  });
});

describe("topPerformers", () => {
  it("ranks by actual points when final, else projection, and skips byes", () => {
    const players = [
      line({ player_id: 1, name: "A", projection: { ...line({ player_id: 0, name: "" }).projection!, points: 20 } }),
      line({ player_id: 2, name: "B", game_status: "final", actual_points: 30 }),
      line({ player_id: 3, name: "C", game_status: "bye", projection: null }),
    ];
    expect(topPerformers(players).map((p) => p.player_id)).toEqual([2, 1]);
  }); // prettier-ignore
});

describe("live game day (P2)", () => {
  it("shows points so far and where the player is heading", () => {
    const p = line({
      player_id: 1, name: "Live Guy", game_status: "in_progress", live_points: 8, remaining_fraction: 0.5,
    });
    expect(headlinePoints(p)).toEqual({ main: "8.0", sub: "heading to 14.0" }); // 8 + 12 x 0.5
    expect(bestPoints(p)).toBe(14);
  });

  it("falls back to the projection before any live points arrive", () => {
    const p = line({ player_id: 2, name: "Early", game_status: "in_progress" });
    expect(headlinePoints(p).main).toBe("12.0");
    expect(bestPoints(p)).toBe(12);
  });
});

describe("explanation (P4 step 9, ADR-084)", () => {
  const usual = { name: "usual", value: 13.4, effect: 0, note: "His last 5 games" };
  it("says the total against his usual, then arrows and facts with no points", () => {
    const e = explanation(15.0, [
      usual,
      { name: "matchup", value: 2, effect: 1.1, note: "CHI allows the 3rd-most receiving yards to WRs" },
      { name: "efficiency", value: -1, effect: -0.3, note: "Catching 61% of targets lately (usually 68%)" },
    ]);
    expect(e?.headline).toBe("15.0, up from usually 13.4");
    expect(e?.reasons.map((r) => `${r.arrow} ${r.label}: ${r.note}`)).toEqual([
      "↑↑ Matchup: CHI allows the 3rd-most receiving yards to WRs",
      "↓ Efficiency: Catching 61% of targets lately (usually 68%)",
    ]);
    expect(JSON.stringify(e)).not.toContain("1.1");
  });
  it("starts a player with no recent games from his position's average", () => {
    const e = explanation(6.0, [{ name: "average", value: 7.2, effect: 0, note: "An average WR: no recent games" }]);
    expect(e?.headline).toBe("6.0, down from an average WR (7.2)");
  });
  it("words a defense's and a kicker's reasons for what they are (ADR-088)", () => {
    const its = { name: "usual", value: 8.1, effect: 0, note: "Its last 5 games" };
    const role = { name: "role", value: 1, effect: 0.6, note: "3.4 sacks a game lately (usually 2.1)" };
    const opp = { name: "matchup", value: 1, effect: 0.5, note: "PHI gives up 3.3 sacks a game this season" };
    expect(explanation(10.7, [its, role, opp], "DEF")?.reasons.map((r) => r.label)).toEqual([
      "Defense's form",
      "Opposing offense",
    ]);
    expect(explanation(9.0, [usual, { ...role, note: "1.2 field-goal tries a game" }], "K")?.reasons[0]?.label).toBe(
      "Kicking chances",
    );
    expect(explanation(9.0, [usual, role], "WR")?.reasons[0]?.label).toBe("Role");
  });
  it("leaves model 1.0.0's factors to the old chips", () => {
    expect(explanation(12, [{ name: "baseline", value: 11, effect: 11, note: "" }])).toBeNull();
    expect(explanation(12, [])).toBeNull();
  });
});
