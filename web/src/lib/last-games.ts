/** The player sheet's "Last 5 games" chart (ADR-128): bars oldest first, the average, and gaps. */
import type { Schemas } from "@/lib/api/client";

type Game = Schemas["GameLine"];

export interface LastGames {
  /** Oldest first; height is the bar's share of the chart (0-1). */
  games: (Game & { height: number })[];
  /** His average over these games, and its height on the same scale for the dashed line (ADR-145). */
  average: number;
  averageHeight: number;
  /** Weeks inside the span with no game, in words; empty when the weeks run on. */
  note: string;
}

export function lastGames(recent: readonly Game[]): LastGames {
  const sorted = [...recent].sort((a, b) => a.week - b.week);
  const top = Math.max(...sorted.map((g) => g.points), 0) || 1;
  const average = sorted.reduce((s, g) => s + g.points, 0) / (sorted.length || 1);
  // Weeks inside the span with no game: a bye or a missed game; the data doesn't say which.
  const missing = sorted.slice(1).flatMap((g, i) => {
    const gap = [];
    for (let w = sorted[i]!.week + 1; w < g.week; w++) gap.push(w);
    return gap;
  });
  return {
    games: sorted.map((g) => ({ ...g, height: g.points / top })),
    average,
    averageHeight: average / top,
    note: missing.length ? `No game in week${missing.length > 1 ? "s" : ""} ${missing.join(", ")}` : "",
  };
}
