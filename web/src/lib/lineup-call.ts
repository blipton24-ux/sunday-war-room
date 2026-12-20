/**
 * The Lineup screen's call (ADR-123, ADR-128): the swaps to make, each tagged with the slot it
 * fills, and the slot moves that go with them. Pure functions, tested in lineup-call.test.ts.
 */
import type { Schemas } from "@/lib/api/client";

import { f1, lastName } from "./format";
import { isOut } from "./insights";
import { slotLabel } from "./positions";

type Lineup = Schemas["LineupOut"];
type Swap = Schemas["SwapOut"];
type Move = Schemas["MoveOut"];

export interface CallLine {
  /** The slot the incoming player ends up in ("FLEX" when an RB replaces a WR via FLEX). */
  slot: string;
  swap: Swap;
  /** The move that makes room for him, shown under the line. */
  move: Move | null;
  /** The line in words for screen readers (strikethrough is not read). */
  spoken: string;
}

/** The call's lines, plus the moves that belong to no swap (ADR-082 flex placement). */
export function callLines(lineup: Lineup): { lines: CallLine[]; moves: Move[] } {
  const slotOf = new Map<number, string>();
  for (const [slot, pid] of lineup.optimal) if (typeof pid === "number") slotOf.set(pid, String(slot));
  const free = [...lineup.moves];
  const lines = lineup.swaps.map((swap) => {
    const slot = slotOf.get(swap.player_in.player_id) ?? swap.slot;
    // The move that makes room: a starter leaving the incoming player's slot for the benched one's.
    const i = free.findIndex((m) => m.from_slot === slot && m.to_slot === swap.slot);
    const move = i >= 0 ? (free.splice(i, 1)[0] ?? null) : null;
    return { slot, swap, move, spoken: spoken(slot, swap, move) };
  });
  return { lines, moves: free };
}

function spoken(slot: string, swap: Swap, move: Move | null): string {
  const out = swap.player_out ? `, sit ${swap.player_out.name}` : "";
  const then = move
    ? ` Then move ${move.player.name} from ${slotLabel(move.from_slot)} to ${slotLabel(move.to_slot)}.`
    : "";
  return `${slotLabel(slot)}: start ${swap.player_in.name}${out}, gains ${f1(swap.gain)} points.${then}`;
}

export type TagTone = "good" | "bad" | "warn" | "muted";
export interface RowTag {
  tone: TagTone;
  label: string;
}

/**
 * Tags for the rows the call changes, by player id (ADR-125, ADR-128): SIT, START, CLOSE on a
 * Questionable starter, "TO WR" on a starter who moves. Every other row has none.
 */
export function rowTags(lineup: Lineup): Map<number, RowTag> {
  const tags = new Map<number, RowTag>();
  const starters = new Set(lineup.starters.map((p) => p.player_id));
  for (const q of lineup.questionable) {
    if (starters.has(q.player.player_id)) tags.set(q.player.player_id, { tone: "warn", label: "CLOSE" });
  }
  for (const m of lineup.moves) {
    tags.set(m.player.player_id, { tone: "muted", label: `TO ${slotLabel(m.to_slot)}` });
  }
  for (const s of lineup.swaps) {
    if (s.player_out) tags.set(s.player_out.player_id, { tone: "bad", label: "SIT" });
    tags.set(s.player_in.player_id, { tone: "good", label: "START" });
  }
  return tags;
}

/**
 * The call card's Open button (ADR-124): the user's team on the platform, where the change is
 * made. ESPN needs its own team id; without it there is no link and the card says so in words.
 */
export function platformLink(
  league: Schemas["LeagueOut"],
  espnTeamId: string | null,
): { name: string; label: string; href: string } | null {
  if (league.platform === "sleeper") {
    return { name: "Sleeper", label: "Open Sleeper", href: `https://sleeper.com/leagues/${league.external_id}/team` };
  }
  if (league.platform === "espn" && espnTeamId) {
    const q = `leagueId=${league.external_id}&teamId=${espnTeamId}&seasonId=${league.season}`;
    return { name: "ESPN", label: "Open ESPN", href: `https://fantasy.espn.com/football/team?${q}` };
  }
  return null;
}

export interface WeekResult {
  outcome: "WON" | "LOST" | "TIED" | null;
  scored: number;
  /** What we projected for his starters; null when none of them has a stored projection. */
  projected: number | null;
  them: number | null;
}

const round1 = (n: number) => Math.round(n * 10) / 10;
const rowsTotal = (lines: readonly Schemas["PlayerLine"][]) =>
  round1(lines.reduce((s, p) => s + (p.actual_points ?? 0), 0));

/**
 * The platform's score, unless it disagrees badly with the finished rows shown under it (a
 * score stored mid-week and never updated): then the rows' total, so the verdict matches them.
 * Small differences stay: some scoring rules aren't projected, so the rows can run a little off.
 * With no rows to compare against, the platform's score stands.
 */
function trustedScore(platform: number | null, lines: readonly Schemas["PlayerLine"][]): number | null {
  if (platform == null || lines.length === 0) return platform;
  const rows = rowsTotal(lines);
  return Math.abs(platform - rows) <= Math.max(10, rows * 0.15) ? platform : rows;
}

/**
 * The finished week's one line (ADR-125): what the user scored against what we projected, and
 * the result. Null until every starter's game on both teams is over (a bye counts as over).
 */
export function weekResult(lineup: Lineup, matchup: Schemas["MatchupOut"] | undefined): WeekResult | null {
  const over = (p: Schemas["PlayerLine"]) => p.game_status === "final" || p.game_status === "bye";
  // Both teams' games: a Monday-night opponent can still change the result.
  const done = lineup.starters.every(over) && (matchup?.opponent?.starters ?? []).every(over);
  if (!done || !matchup || matchup.me.score == null) return null;
  const scored = trustedScore(matchup.me.score, lineup.starters) ?? 0;
  const them = trustedScore(matchup.opponent?.score ?? null, matchup.opponent?.starters ?? []);
  const projected = lineup.starters.some((p) => p.projection)
    ? round1(lineup.starters.reduce((s, p) => s + (p.projection?.points ?? 0), 0))
    : null;
  const outcome = them == null ? null : scored > them ? "WON" : scored < them ? "LOST" : "TIED";
  return { outcome, scored, projected, them };
}

/** The reason under a call line (ADR-128), from what the lineup already holds. */
export function callReason(swap: Swap): string {
  const out = swap.player_out;
  if (!out) return `Your ${slotLabel(swap.slot)} spot is empty`;
  if (isOut(out.injury_status)) return `${lastName(out.name)} is out`;
  if (out.game_status === "bye") return `${lastName(out.name)} is on bye`;
  if (out.injury_status?.toLowerCase() === "doubtful") return `${lastName(out.name)} is doubtful`;
  const a = swap.player_in.projection?.points ?? 0;
  const b = out.projection?.points ?? 0;
  return `${lastName(swap.player_in.name)} projects ${f1(a)}, ${lastName(out.name)} ${f1(b)}`;
}

/** True while any of the user's players is mid-game: the Lineup query polls then, like Matchup. */
export function lineupIsLive(lineup: Lineup | undefined): boolean {
  return [...(lineup?.starters ?? []), ...(lineup?.bench ?? [])].some((p) => p.game_status === "in_progress");
}

/**
 * The note beside "Starters": "proj 102.6" before kickoff, "45.5 so far" during (final points plus
 * the platform's live points), the total once every starter is final.
 */
export function startersNote(starters: readonly Schemas["PlayerLine"][], projected: number): string {
  const started = starters.filter((p) => p.game_status === "in_progress" || p.game_status === "final");
  if (started.length === 0) return `proj ${f1(projected)}`;
  const sofar = started.reduce((s, p) => s + (p.actual_points ?? p.live_points ?? 0), 0);
  const done = starters.every((p) => p.game_status === "final" || p.game_status === "bye");
  return done ? f1(sofar) : `${f1(sofar)} so far`;
}
