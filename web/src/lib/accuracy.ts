import type { Schemas } from "@/lib/api/client";

/** The words and picks behind the Accuracy posters (ADR-160). A losing record reads as plainly
 * as a winning one. */

type Accuracy = Schemas["AccuracyOut"];
type Calls = Schemas["AccuracyCalls"];
export type Call = Schemas["AccuracyCall"];

/** The 2022-2025 test (docs/Build-Plan/ML-Evaluation-Report.md, half PPR): the model was closer
 * than each player's season average in all four seasons. Shown until a season has its own record. */
export const PAST_SEASONS = { won: 4, lost: 0, first: 2022, last: 2025 };

const POSITION_NAMES: Record<string, string> = {
  QB: "Quarterbacks",
  RB: "Running backs",
  WR: "Receivers",
  TE: "Tight ends",
  K: "Kickers",
  DEF: "Defenses",
};

const plural = (n: number, one: string, many = `${one}s`) => (n === 1 ? one : many);
const listed = (names: string[]) =>
  names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;

/** "+8", "0" or "−11": whole points, with a real minus sign. */
export function signed(points: number): string {
  const n = Math.round(points);
  return n > 0 ? `+${n}` : n < 0 ? `−${-n}` : "0";
}

/** "Tyler Warren" -> "Warren", "Brian Thomas Jr." -> "Thomas", a defense keeps its nickname. */
export function lastName(name: string): string {
  const parts = name.split(" ").filter((p) => !/^(jr\.?|sr\.?|ii|iii|iv|v)$/i.test(p));
  return parts.length > 1 ? parts[parts.length - 1]! : name;
}

export const callTitle = (c: Call) =>
  c.player_out
    ? `${lastName(c.player_in)} over ${lastName(c.player_out)}`
    : `${lastName(c.player_in)} in an empty spot`;

export const isRight = (c: Call) => c.gain > 0;

/** What every call together was worth: null before the first call. */
export function pointsLine(calls: Calls): { lead: string; strong: string; rest: string } | null {
  const n = calls.calls.length;
  if (n === 0) return null;
  const points = Math.round(calls.points);
  const each = n === 1 ? "it" : "every one";
  const amount = `${Math.abs(points)} ${plural(Math.abs(points), "point")}`;
  if (points > 0) return { lead: "That's ", strong: amount, rest: ` if you made ${each}.` };
  if (points === 0) return { lead: "Making them ", strong: "changed nothing", rest: " so far." };
  return { lead: `Making ${each} would have `, strong: `cost ${amount}`, rest: ". Go with your gut for now." };
}

/** The latest week on the calls poster: its graded calls, or one line on why there are none. */
export function weekStrip(a: Accuracy): { calls: Call[]; note: string | null } {
  const { calls, week } = a;
  if (!calls || week == null || a.season_over || !calls.week_checked) return { calls: [], note: null };
  const graded = calls.calls.filter((c) => c.week === week);
  const open = calls.pending
    ? `Week ${week}: ${calls.pending} ${plural(calls.pending, "call")} still to play.`
    : graded.length === 0
      ? `Week ${week}: no calls. Your lineup was already our best one.`
      : null;
  return { calls: graded, note: open };
}

/** The best call and the worst; none until there are two calls to choose from. */
export function bestAndWorst(calls: Call[]): { best: Call; worst: Call | null } | null {
  if (calls.length < 2) return null;
  const sorted = [...calls].sort((a, b) => b.gain - a.gain);
  const worst = sorted[sorted.length - 1]!;
  return isRight(sorted[0]!) ? { best: sorted[0]!, worst: isRight(worst) ? null : worst } : null;
}

export function guessLines(a: Accuracy): { title: string; strong: string; rest: string; small: string } | null {
  const g = a.guess;
  if (!g || a.week == null) return null;
  const ahead = g.closer_pct > 0;
  const [miss, guess] = a.season_over ? [g.season_miss, g.season_guess_miss] : [g.week_miss, g.week_guess_miss];
  const left = a.games_left > 0 && !a.season_over;
  const when = a.season_over ? "All season" : `Week ${a.week}${left ? " so far" : ""}`;
  return {
    title: ahead ? "Our projections beat the simple guess" : "Our projections against the simple guess",
    strong: g.closer_pct === 0 ? "No closer" : `${Math.abs(g.closer_pct)}% ${ahead ? "closer" : "further off"}`,
    rest: " this season than guessing each player's average.",
    small:
      `${when}: off by ${miss.toFixed(1)} points a player, the guess by ${guess.toFixed(1)}.` +
      (left ? ` ${a.games_left} ${plural(a.games_left, "game")} left.` : ""),
  };
}

/** Bars for the positions we were closer at, longest first; the others are named in words. */
export function positionLines(byPosition: Record<string, number>): {
  title: string;
  bars: { name: string; pct: number }[];
  note: string;
} {
  const all = Object.entries(byPosition)
    .map(([pos, pct]) => ({ name: POSITION_NAMES[pos] ?? pos, pct }))
    .sort((a, b) => b.pct - a.pct);
  const bars = all.filter((p) => p.pct > 0);
  const behind = all.filter((p) => p.pct <= 0).map((p) => p.name.toLowerCase());
  return {
    title: behind.length === 0 ? "Closer at every position" : `Closer at ${bars.length} of ${all.length} positions`,
    bars,
    note:
      behind.length === 0
        ? "How much closer we land than the simple guess."
        : `Not ahead of the guess at ${listed(behind)}.`,
  };
}

/** The share of players inside the range we gave, as the nearest simple "3 in 4". */
export function inRangeText(share: number): string {
  let best: [number, number] = [0, 1];
  for (const outOf of [3, 4, 5, 10]) {
    const n = Math.round(share * outOf);
    if (Math.abs(n / outOf - share) < Math.abs(best[0] / best[1] - share) - 0.02) best = [n, outOf];
  }
  return `${best[0]} in ${best[1]}`;
}

/** "Weeks 1 to 14 were worked out afterwards, …": null when every week was live (ADR-087). */
export function rebuiltNote(weeks: number[]): string | null {
  if (weeks.length === 0) return null;
  const spans: string[] = [];
  let start = weeks[0]!;
  weeks.forEach((w, i) => {
    if (weeks[i + 1] === w + 1) return;
    spans.push(start === w ? `${w}` : `${start} to ${w}`);
    start = weeks[i + 1] ?? w;
  });
  const one = weeks.length === 1;
  return `${one ? "Week" : "Weeks"} ${listed(spans)} ${one ? "was" : "were"} worked out afterwards, using only what was known before each game.`;
}
