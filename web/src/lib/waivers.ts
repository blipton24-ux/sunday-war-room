/**
 * Waivers screen words and rules (P6, ADR-140 to ADR-143). Pure functions (unit tested).
 * Text is written in sentences: no middle dots between words (ADR-142).
 */

import type { Schemas } from "./api/client";
import { kickoffLabel, platformName } from "./format";
import { ordinal, plural } from "./home";
import { positionLabel } from "./positions";

type Row = Schemas["WaiverPlayer"];
type Waivers = Schemas["WaiversOut"];

/** The league's rules in one or two sentences, under the title. */
export function rulesLine(w: Waivers): string {
  let first: string;
  if (w.waiver_kind === "faab") first = `$${w.faab_remaining ?? 0} of $${w.faab_budget ?? 0} left to bid.`;
  else if (w.waiver_kind === "none") return "No waivers in this league: every free agent can be added now.";
  else if (w.my_waiver_position) first = `You're ${ordinal(w.my_waiver_position)} in the claim order.`;
  else first = "Claims go by waiver priority.";
  return w.clear_days > 0 ? `${first} Dropped players stay on waivers for ${plural(w.clear_days, "day")}.` : first;
}

export function statusText(r: Row): string {
  if (r.status !== "waivers" || !r.on_waivers_until) return "Free agent, add now";
  return `On waivers until ${kickoffLabel(r.on_waivers_until)}`;
}

export function bidText(r: Row): string | null {
  if (r.bid_low == null || r.bid_high == null) return null;
  return r.bid_low === r.bid_high ? `$${r.bid_low}` : `$${r.bid_low}–${r.bid_high}`;
}

/** A row's second line: who goes, then the bid or how to get him. */
export function rowLine(r: Row): string {
  const bid = bidText(r);
  const how = bid ? `bid ${bid}` : r.status === "waivers" ? "claim" : "add now";
  if (!r.drop) return `Open roster spot, ${how}`;
  if (r.section === "bench" && r.drop_points_per_week != null) {
    return `Replaces ${r.drop.name} (${r.drop_points_per_week.toFixed(1)}), ${how}`;
  }
  return `Drop ${r.drop.name}, ${how}`;
}

export function actionLabel(r: Row, platform: string): string {
  return `${r.status === "waivers" ? "Claim" : "Add"} on ${platformName(platform)}`;
}

/** The league's free agents on its platform, where the move is made (ADR-143). */
export function waiverLink(league: Pick<Schemas["LeagueOut"], "platform" | "external_id" | "season">): string | null {
  if (league.platform === "sleeper") return `https://sleeper.com/leagues/${league.external_id}/players`;
  if (league.platform === "espn") {
    return `https://fantasy.espn.com/football/players/add?leagueId=${league.external_id}&seasonId=${league.season}`;
  }
  return null;
}

/**
 * A player line for the sheet from a waiver row, used until the full line loads (a free agent
 * has no slot, game or news yet; the projection endpoint fills those in).
 */
export function lineFromRef(p: Row["player"]): Schemas["PlayerLine"] {
  return {
    player_id: p.player_id,
    name: p.name,
    position: p.position,
    nfl_team: p.nfl_team,
    headshot_url: p.headshot_url,
    injury_status: p.injury_status,
    slot: "FA",
    opponent: null,
    kickoff_at: null,
    game_status: "upcoming",
    projection: null,
    actual_points: null,
    has_ball: false,
  };
}

/** The call is the best lineup add; the rest stay in their sections, best first (ADR-140). */
export function splitWaivers(players: Row[]): { call: Row | null; lineup: Row[]; bench: Row[] } {
  const lineup = players.filter((p) => p.section === "lineup");
  const bench = players.filter((p) => p.section === "bench");
  // The best add improves the lineup; when no add does, it is the best bench upgrade (owner,
  // 2026-12-20, ADR-153).
  const call = lineup[0] ?? bench[0] ?? null;
  return {
    call,
    lineup: lineup.slice(1, 1 + PER_LIST),
    bench: bench.filter((p) => p !== call).slice(0, PER_LIST),
  };
}

/** Rows per list under the call; anything further down is on Rankings (ADR-145). */
export const PER_LIST = 3;

/** "RB12": his position and rank there, from Rankings; just the position when unranked. */
export function rankText(position: string | null, rank: number | undefined): string {
  return `${positionLabel(position)}${rank ?? ""}`;
}
