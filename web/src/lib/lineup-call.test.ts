import { describe, expect, it } from "vitest";

import type { Schemas } from "@/lib/api/client";

import { callLines, callReason, lineupIsLive, platformLink, rowTags, startersNote, weekResult } from "./lineup-call";

type Line = Schemas["PlayerLine"];

function line(player_id: number, name: string, slot: string, position = "WR"): Line {
  return {
    player_id, name, position, slot, nfl_team: "LAC", headshot_url: null, injury_status: null,
    opponent: "@KC", kickoff_at: null, game_status: "upcoming", projection: null,
    actual_points: null, has_ball: false,
  }; // prettier-ignore
}

const mcconkey = line(1, "Ladd McConkey", "WR");
const harris = line(2, "Tre' Harris", "FLEX");
const vaki = line(3, "Sione Vaki", "BN", "RB");
const etienne = line(4, "Travis Etienne", "RB", "RB");
const irving = line(5, "Bucky Irving", "BN", "RB");

function lineup(over: Partial<Schemas["LineupOut"]>): Schemas["LineupOut"] {
  return {
    league_id: 1, week: 14, as_of: null, model_version: "2.1.0", slots: [], starters: [mcconkey, harris, etienne],
    bench: [vaki, irving], optimal: [], swaps: [], moves: [], questionable: [], current_points: 0,
    optimal_points: 0, win_probability_current: null, win_probability_optimal: null, ...over,
  }; // prettier-ignore
}

describe("callLines", () => {
  // The mockup's Sunday: McConkey is out; Vaki (an RB) can only come in at FLEX, so Harris
  // moves from FLEX to WR (ADR-128).
  const sunday = lineup({
    optimal: [
      ["WR", 2],
      ["FLEX", 3],
      ["RB", 5],
    ],
    swaps: [
      { slot: "WR", player_in: vaki, player_out: mcconkey, gain: 13.3 },
      { slot: "RB", player_in: irving, player_out: etienne, gain: 1.8 },
    ],
    moves: [{ player: harris, from_slot: "FLEX", to_slot: "WR" }],
  });

  it("tags each swap with the slot the incoming player ends up in", () => {
    expect(callLines(sunday).lines.map((l) => l.slot)).toEqual(["FLEX", "RB"]);
  });

  it("puts the move that makes room under its swap", () => {
    const { lines, moves } = callLines(sunday);
    expect(lines[0]!.move?.player.name).toBe("Tre' Harris");
    expect(lines[1]!.move).toBeNull();
    expect(moves).toEqual([]);
  });

  it("keeps a move that belongs to no swap on its own line", () => {
    // ADR-082 flex placement: a Monday-night WR moves to FLEX with no one coming in.
    const flex = lineup({ optimal: [["WR", 2], ["FLEX", 1]], moves: [
      { player: mcconkey, from_slot: "WR", to_slot: "FLEX" },
      { player: harris, from_slot: "FLEX", to_slot: "WR" },
    ] }); // prettier-ignore
    const { lines, moves } = callLines(flex);
    expect(lines).toEqual([]);
    expect(moves.map((m) => m.player.name)).toEqual(["Ladd McConkey", "Tre' Harris"]);
  });

  it("speaks each line in words, slot and move included (ADR-128)", () => {
    expect(callLines(sunday).lines[0]!.spoken).toBe(
      "FLEX: start Sione Vaki, sit Ladd McConkey, gains 13.3 points. Then move Tre' Harris from FLEX to WR.",
    );
  });
});

describe("rowTags", () => {
  it("tags only the rows the call changes (ADR-125, ADR-128)", () => {
    const hock = line(6, "T.J. Hockenson", "TE", "TE");
    const l = lineup({
      starters: [mcconkey, harris, etienne, hock],
      optimal: [
        ["WR", 2],
        ["FLEX", 3],
        ["RB", 5],
        ["TE", 6],
      ],
      swaps: [
        { slot: "WR", player_in: vaki, player_out: mcconkey, gain: 13.3 },
        { slot: "RB", player_in: irving, player_out: etienne, gain: 1.8 },
      ],
      moves: [{ player: harris, from_slot: "FLEX", to_slot: "WR" }],
      questionable: [
        {
          player: hock,
          kind: "start_if_active",
          slot: "TE",
          p_play: 0.7,
          status_due: null,
          fallback: null,
          advice: "",
        },
      ],
    });
    const tags = rowTags(l);
    expect(Object.fromEntries(tags)).toEqual({
      1: { tone: "bad", label: "SIT" },
      2: { tone: "muted", label: "TO WR" },
      3: { tone: "good", label: "START" },
      4: { tone: "bad", label: "SIT" },
      5: { tone: "good", label: "START" },
      6: { tone: "warn", label: "CLOSE" },
    });
  });

  it("gives a benched Questionable player no CLOSE tag", () => {
    const l = lineup({
      questionable: [
        {
          player: vaki,
          kind: "benched_low_chance",
          slot: null,
          p_play: 0.3,
          status_due: null,
          fallback: null,
          advice: "",
        },
      ],
    });
    expect(rowTags(l).size).toBe(0);
  });
});

describe("platformLink", () => {
  const league = (platform: string): Schemas["LeagueOut"] => ({
    id: 1, platform, external_id: "998877", season: 2026, name: "Fixture League", avatar_url: null,
    current_week: 14, my_team_id: 7, last_synced_at: null, sync_status: null, needs_reconnect: false, disconnected: false,
  }); // prettier-ignore

  it("opens the user's team on Sleeper", () => {
    expect(platformLink(league("sleeper"), null)).toEqual({
      name: "Sleeper",
      label: "Open Sleeper",
      href: "https://sleeper.com/leagues/998877/team",
    });
  });

  it("opens the user's team on ESPN with ESPN's team id", () => {
    expect(platformLink(league("espn"), "4")?.href).toBe(
      "https://fantasy.espn.com/football/team?leagueId=998877&teamId=4&seasonId=2026",
    );
  });

  it("gives no link when ESPN's team id is unknown", () => {
    expect(platformLink(league("espn"), null)).toBeNull();
  });
});

describe("weekResult", () => {
  const fin = (id: number, actual: number, proj: number): Line => ({
    ...line(id, `P${id}`, "WR"), game_status: "final", actual_points: actual,
    projection: { points: proj, p10: 0, p50: proj, p90: 0, frozen: true, computed_at: "", model_version: "2.1.0" },
  }); // prettier-ignore
  const side = (score: number | null): Schemas["TeamSide"] => ({
    team_id: 1, name: "T", owner_name: null, avatar_url: null, record: "9-4", score, projected_total: 0, starters: [], bench: [],
  }); // prettier-ignore
  const matchup = (me: number, opp: number | null): Schemas["MatchupOut"] => ({
    league_id: 1, week: 13, as_of: null, model_version: "2.1.0", slots: [], me: side(me),
    opponent: opp == null ? null : side(opp), mine: true, outlook: null, unsupported_rules: [], live: false,
  }); // prettier-ignore

  it("sums the week once every starter's game is final", () => {
    const l = lineup({ starters: [fin(1, 100.1, 90), fin(2, 52.3, 51)] });
    expect(weekResult(l, matchup(152.4, 84.2))).toEqual({ outcome: "WON", scored: 152.4, projected: 141, them: 84.2 });
  });

  // Regression: ISSUE-003 — found by /qa on 2026-12-18. A past week's stored matchup score was
  // stale (0.0 against 2.5) while the rows showed 102.7 against 76.7, so the page said LOST.
  it("uses the rows when the stored matchup score disagrees badly with them", () => {
    const l = lineup({ starters: [fin(1, 102.7, 100)] });
    const m = matchup(0, 2.5);
    m.opponent!.starters = [fin(7, 76.7, 70)];
    expect(weekResult(l, m)).toMatchObject({ outcome: "WON", scored: 102.7, them: 76.7 });
  });

  it("keeps the platform's score when it is close to the rows (unscored rules differ a little)", () => {
    const l = lineup({ starters: [fin(1, 100, 90)] });
    const m = matchup(103.5, 80);
    m.opponent!.starters = [fin(7, 79, 70)];
    expect(weekResult(l, m)).toMatchObject({ scored: 103.5, them: 80 });
  });

  // Regression: ISSUE-002 — a finished week with no stored projections said "Projected 0.0".
  it("has no projected total when no starter has a projection", () => {
    const noProj = { ...fin(1, 138.9, 0), projection: null };
    expect(weekResult(lineup({ starters: [noProj] }), matchup(138.9, 130.7))?.projected).toBeNull();
  });

  it("is null while the opponent still has a game to play (Monday night)", () => {
    const l = lineup({ starters: [fin(1, 152.4, 141)] });
    const m = matchup(152.4, 84.2);
    m.opponent!.starters = [fin(7, 84.2, 90), line(8, "Monday QB", "QB")];
    expect(weekResult(l, m)).toBeNull();
  });

  it("is null while a starter still has a game to play", () => {
    const l = lineup({ starters: [fin(1, 100, 90), line(2, "P2", "WR")] });
    expect(weekResult(l, matchup(100, 80))).toBeNull();
  });

  it("has no outcome in a week without an opponent", () => {
    const l = lineup({ starters: [fin(1, 100, 90)] });
    expect(weekResult(l, matchup(100, null))?.outcome).toBeNull();
  });
});

describe("callReason", () => {
  const proj = (p: Line, points: number): Line => ({
    ...p, projection: { points, p10: 0, p50: points, p90: 0, frozen: false, computed_at: "", model_version: "2.1.0" },
  }); // prettier-ignore

  it("says the benched player is out", () => {
    const out = { ...mcconkey, injury_status: "Out" };
    expect(callReason({ slot: "WR", player_in: vaki, player_out: out, gain: 13.3 })).toBe("McConkey is out");
  });

  it("says the benched player is on bye", () => {
    const bye = { ...mcconkey, game_status: "bye" as const };
    expect(callReason({ slot: "WR", player_in: vaki, player_out: bye, gain: 13.3 })).toBe("McConkey is on bye");
  });

  it("otherwise compares the two projections", () => {
    const s = { slot: "RB", player_in: proj(irving, 11), player_out: proj(etienne, 9.2), gain: 1.8 };
    expect(callReason(s)).toBe("Irving projects 11.0, Etienne 9.2");
  });

  it("fills an empty slot", () => {
    expect(callReason({ slot: "RB", player_in: proj(irving, 11), player_out: null, gain: 11 })).toBe(
      "Your RB spot is empty",
    );
  });
});

describe("live Lineup", () => {
  const at = (p: Line, game_status: Line["game_status"], points: Partial<Line> = {}): Line => ({
    ...p,
    game_status,
    ...points,
  });

  it("polls only while one of the user's players is mid-game, bench included", () => {
    expect(lineupIsLive(undefined)).toBe(false);
    expect(lineupIsLive(lineup({}))).toBe(false);
    expect(lineupIsLive(lineup({ starters: [at(mcconkey, "final", { actual_points: 9 })] }))).toBe(false);
    expect(lineupIsLive(lineup({ bench: [at(vaki, "in_progress", { live_points: 3 })] }))).toBe(true);
  });

  it("adds final and live points so far, matching the platform's score", () => {
    const starters = [
      at(mcconkey, "final", { actual_points: 17.18, live_points: 17.18 }),
      at(harris, "in_progress", { live_points: 17.9 }),
      at(etienne, "upcoming"),
    ];
    expect(startersNote(starters, 102.6)).toBe("35.1 so far");
  });

  it("reads the projection before kickoff and the total once every starter is done", () => {
    expect(startersNote([mcconkey, harris], 102.6)).toBe("proj 102.6");
    const done = [at(mcconkey, "final", { actual_points: 12 }), at(harris, "bye")];
    expect(startersNote(done, 102.6)).toBe("12.0");
  });
});
