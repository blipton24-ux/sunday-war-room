/** The player sheet's "Last 5 games" chart (ADR-128): bars oldest first, the average, and gaps. */
import type { Schemas } from "@/lib/api/client";

import { f1 } from "./format";

type Game = Schemas["GameLine"];

export interface LastGames {
  /** Oldest first; height is the bar's share of the chart (0-1). */
  games: (Game & { height: number })[];
  /** This week's projection on the same scale, for the dashed line; null without one. */
  projection: number | null;
  note: string;
}

export function lastGames(recent: readonly Game[], projected: number | null): LastGames {
  const sorted = [...recent].sort((a, b) => a.week - b.week);
  const top = Math.max(...sorted.map((g) => g.points), projected ?? 0) || 1;
  const avg = sorted.reduce((s, g) => s + g.points, 0) / (sorted.length || 1);
  // Weeks inside the span with no game: a bye or a missed game; the data doesn't say which.
  const missing = sorted.slice(1).flatMap((g, i) => {
    const gap = [];
    for (let w = sorted[i]!.week + 1; w < g.week; w++) gap.push(w);
    return gap;
  });
  const gapNote = missing.length ? ` · no game in week${missing.length > 1 ? "s" : ""} ${missing.join(", ")}` : "";
  return {
    games: sorted.map((g) => ({ ...g, height: g.points / top })),
    projection: projected == null ? null : projected / top,
    note: `avg ${f1(avg)}${gapNote}`,
  };
}
