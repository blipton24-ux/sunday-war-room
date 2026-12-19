/** Matchup screen logic, kept out of the components so each rule is tested (ADR-131, ADR-133). */

import type { Schemas } from "@/lib/api/client";

import { f1, lastName, pct } from "./format";

type Line = Schemas["PlayerLine"];
type Matchup = Schemas["MatchupOut"];

/** LIVE while anyone is playing; FINAL once every starter with a game is done; else not started. */
export function gameState(m: Matchup): "live" | "final" | null {
  const all = [...m.me.starters, ...(m.opponent?.starters ?? [])].filter((p) => p.game_status !== "bye");
  if (all.some((p) => p.game_status === "in_progress")) return "live";
  if (all.length > 0 && all.every((p) => p.game_status === "final")) return "final";
  return null;
}

/**
 * The two big numbers on the board: points so far once anything is scored or playing, the
 * projected totals before that (the tag then says PROJ, ADR-112).
 */
export function boardScores(m: Matchup): { mine: number; theirs: number; projected: boolean } {
  const scored = gameState(m) != null || (m.me.score ?? 0) > 0 || (m.opponent?.score ?? 0) > 0;
  return scored
    ? { mine: m.me.score ?? 0, theirs: m.opponent?.score ?? 0, projected: false }
    : { mine: m.me.projected_total, theirs: m.opponent?.projected_total ?? 0, projected: true };
}

/** "4:25 pm" in the viewer's time zone. */
export function kickoffTime(iso: string | null | undefined): string {
  if (!iso) return "";
  return new Date(iso)
    .toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })
    .replace(/\s+/g, " ")
    .toLowerCase();
}

export type CellKind = "live" | "final" | "upcoming" | "bye" | "empty";
export type Cell = { kind: CellKind; value: string; sub: string };

/** One player's number and the small line under it, by game state (ADR-131). */
export function cellValue(p: Line | undefined): Cell {
  if (!p) return { kind: "empty", value: "", sub: "" };
  if (p.game_status === "bye") return { kind: "bye", value: "BYE", sub: "" };
  if (p.game_status === "in_progress")
    return { kind: "live", value: f1(p.live_points ?? 0), sub: p.game_detail ?? "" };
  if (p.game_status === "final")
    return { kind: "final", value: f1(p.actual_points ?? p.live_points ?? 0), sub: "Final" };
  return { kind: "upcoming", value: f1(p.projection?.points), sub: kickoffTime(p.kickoff_at) };
}

const started = (p: Line | undefined) => p?.game_status === "in_progress" || p?.game_status === "final";

/**
 * The leader of a row, in bold; the other side is muted. Projections only while neither has
 * played; once either game has started, points scored (an upcoming player counts as 0), so a
 * live 14.2 is never "behind" a projected 21.3. A tie, a bye and an empty slot lead nothing.
 */
export function rowLeader(a: Line | undefined, b: Line | undefined): "a" | "b" | null {
  const useProjection = !started(a) && !started(b);
  const score = (p: Line | undefined): number => {
    if (!p || p.game_status === "bye") return -1;
    if (useProjection) return p.projection?.points ?? 0;
    if (!started(p)) return 0;
    return p.game_status === "final" ? (p.actual_points ?? p.live_points ?? 0) : (p.live_points ?? 0);
  };
  const x = score(a);
  const y = score(b);
  if (x === y) return null;
  return x > y ? "a" : "b";
}

/** A side's bench as Matchup lists it: no IR or taxi players (ADR-131). */
export function benchOf(side: Matchup["me"] | undefined): Line[] {
  return (side?.bench ?? []).filter((p) => p.slot !== "IR" && p.slot !== "TAXI");
}

/** "Jordan Love" -> "J. Love" for a phone; a team defense ("Baltimore Ravens") -> "Ravens". */
export function shortName(p: Pick<Line, "name" | "position">): string {
  const words = p.name.trim().split(/\s+/);
  if (p.position === "DEF" || words.length < 2) return lastName(p.name);
  return `${words[0]![0]}. ${lastName(p.name)}`;
}

/** Points so far on each bench, or projections before any game has started (ADR-131). */
export function benchTotals(m: Matchup): { mine: number; theirs: number; projected: boolean } {
  const all = [...m.me.starters, ...benchOf(m.me), ...(m.opponent?.starters ?? []), ...benchOf(m.opponent ?? undefined)];
  const projected = !all.some(started);
  const total = (lines: Line[]) =>
    lines.reduce((sum, p) => {
      if (p.game_status === "bye") return sum;
      const c = cellValue(p);
      if (projected) return sum + (p.projection?.points ?? 0);
      return sum + (c.kind === "upcoming" ? 0 : Number(c.value));
    }, 0);
  return { mine: total(benchOf(m.me)), theirs: total(benchOf(m.opponent ?? undefined)), projected };
}

export type Need = { text: string; small: string };

const toPlay = (p: Line) => p.game_status === "upcoming" || p.game_status === "in_progress";

function smallFor(p: Line): string {
  if (p.game_status === "in_progress") return p.game_detail ? `${f1(p.live_points ?? 0)} so far, ${p.game_detail}` : `${f1(p.live_points ?? 0)} so far`;
  return kickoffTime(p.kickoff_at);
}

/**
 * The one line under the bar when it comes down to at most two starters (ADR-133): who has to
 * do what, against the live scores. None above two players left, with nobody left, or with no
 * opponent. The gap is read from the scores, so the line updates with them.
 */
export function needsLine(m: Matchup): Need | null {
  const opp = m.opponent;
  if (!opp) return null;
  const mine = m.me.starters.filter(toPlay);
  const theirs = opp.starters.filter(toPlay);
  const n = mine.length + theirs.length;
  if (n === 0 || n > 2) return null;
  const gap = (opp.score ?? 0) - (m.me.score ?? 0); // positive: the user is behind
  const first = (mine[0] ?? theirs[0])!;
  const small = smallFor(first);
  const names = (ps: Line[]) => ps.map((p) => lastName(p.name)).join(" and ");

  if (gap === 0 && (mine.length === 0 || theirs.length === 0)) {
    const side = mine.length > 0 ? mine : theirs;
    return { text: `${names(side)} ${side.length === 1 ? "decides" : "decide"} it: all square`, small };
  }
  if (theirs.length === 0) {
    if (gap < 0) return { text: `${names(mine)} did it: up ${f1(-gap)}`, small };
    const verb = mine.length === 1 ? "needs" : "need";
    const how = mine.length === 1 ? "" : " together";
    return { text: `${names(mine)} ${verb} ${f1(gap)}${how} to win`.replace(" together to win", " together"), small };
  }
  if (mine.length === 0) {
    if (gap > 0) return { text: `${names(theirs)} did it: they're up ${f1(gap)}`, small };
    const verb = theirs.length === 1 ? "needs" : "need";
    const how = theirs.length === 1 ? "" : " together";
    return { text: `${names(theirs)} ${verb} ${f1(-gap)}${how} to beat you`, small };
  }
  const pair = `${lastName(mine[0]!.name)} vs ${lastName(theirs[0]!.name)}`;
  if (gap > 0) return { text: `${pair}: you need ${f1(gap)} more than him`, small };
  if (gap < 0) return { text: `${pair}: he needs ${f1(-gap)} more than you`, small };
  return { text: `${pair}: all square`, small };
}

export type Result = { main: string; tone: "win" | "loss" | "plain"; other: string | null };

/** The line under the split bar: the win chance, or how a finished week ended. */
export function resultLine(
  state: "live" | "final" | null,
  mine: number,
  theirs: number,
  chance: number | null | undefined,
  opponent: string,
): Result | null {
  if (state === "final") {
    if (mine === theirs) return { main: "Tied", tone: "plain", other: null };
    return mine > theirs
      ? { main: `Won by ${f1(mine - theirs)}`, tone: "win", other: null }
      : { main: `Lost by ${f1(theirs - mine)}`, tone: "loss", other: null };
  }
  if (chance == null) return null;
  return { main: `${pct(chance)} to win`, tone: "plain", other: `${opponent} ${pct(1 - chance)}` };
}

function sentenceFor(p: Line | undefined): string {
  if (!p) return "no player";
  const c = cellValue(p);
  switch (c.kind) {
    case "bye":
      return `${p.name} on bye`;
    case "live":
      return `${p.name} ${c.value}, live${c.sub ? `, ${c.sub}` : ""}`;
    case "final":
      return `${p.name} ${c.value}, final`;
    default:
      return `${p.name}, projected ${c.value}`;
  }
}

/** One sentence per row for a screen reader (the visual row is two halves and a slot). */
export function rowSentence(slot: string, a: Line | undefined, b: Line | undefined): string {
  const right = !b ? "no player" : sentenceFor(b);
  return `${slot}: ${sentenceFor(a)}, against ${right}`;
}
