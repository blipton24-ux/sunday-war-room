/**
 * Waivers screen words and rules (P6, ADR-140 to ADR-143). Pure functions (unit tested).
 * Text is written in sentences: no middle dots between words (ADR-142).
 */

import type { Schemas } from "./api/client";
import { platformName } from "./format";
import { ordinal } from "./home";

type Row = Schemas["WaiverPlayer"];
type Waivers = Schemas["WaiversOut"];

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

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
  const when = new Date(r.on_waivers_until).toLocaleString(undefined, {
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
  });
  return `On waivers until ${when}`;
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

/** The call is the best lineup add; the rest stay in their sections, best first (ADR-140). */
export function splitWaivers(players: Row[]): { call: Row | null; lineup: Row[]; bench: Row[] } {
  const lineup = players.filter((p) => p.section === "lineup");
  return {
    call: lineup[0] ?? null,
    lineup: lineup.slice(1),
    bench: players.filter((p) => p.section === "bench"),
  };
}
