import { describe, expect, it } from "vitest";

import type { Schemas } from "@/lib/api/client";

import { f1, initials, lastName, timeAgo } from "./format";
import { bestPoints, explanation, injuryLabel, isOut } from "./insights";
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

describe("isOut", () => {
  it("knows every word for a player who won't play, from either platform", () => {
    for (const s of ["Out", "IR", "Injured Reserve", "Sus", "PUP", "NFI", "NA"]) expect(isOut(s)).toBe(true);
    for (const s of ["Questionable", "Doubtful", "", null, undefined]) expect(isOut(s)).toBe(false);
  });
});

describe("live game day (P2)", () => {
  it("sorts a live player by points so far plus what is left", () => {
    const p = line({
      player_id: 1, name: "Live Guy", game_status: "in_progress", live_points: 8, remaining_fraction: 0.5,
    });
    expect(bestPoints(p)).toBe(14); // 8 so far + 12 x 0.5 left
  });

  it("falls back to the projection before any live points arrive", () => {
    const p = line({ player_id: 2, name: "Early", game_status: "in_progress" });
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
