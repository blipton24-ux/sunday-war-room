/** The player sheet's season grid, Coming up and usage tiles (ADR-150), as plain data. */
import type { Schemas } from "@/lib/api/client";
import { f1 } from "@/lib/format";

type Game = Schemas["GameLine"];
type Usage = Schemas["UsageStat"];

export interface SeasonCell {
  week: number;
  /** game: he played; bye: his team's bye; out: his team played and he didn't. */
  kind: "game" | "bye" | "out";
  points: number;
  /** 0-3, darker for a bigger game (a share of his best week). */
  level: 0 | 1 | 2 | 3;
  best: boolean;
}

export interface SeasonGrid {
  cells: SeasonCell[];
  totals: { games: number; points: number; perGame: number };
}

/**
 * One square for every week before `week`: his games, his bye and any week he missed. Weeks after
 * `statsThrough` (stats not loaded yet) are left out rather than called missed.
 */
export function seasonGrid(
  games: readonly Game[],
  byeWeek: number | null | undefined,
  week: number,
  statsThrough: number | null | undefined = week - 1,
): SeasonGrid {
  const byWeek = new Map(games.map((x) => [x.week, x.points]));
  const top = Math.max(0, ...games.map((x) => x.points));
  // Weeks before his first game (a late signing, a rookie's first weeks) are left out.
  const first = games.length ? Math.min(...games.map((x) => x.week)) : week;
  const cells: SeasonCell[] = [];
  for (let w = 1; w < week; w++) {
    const points = byWeek.get(w);
    if (points == null) {
      if (w !== byeWeek && (w < first || w > (statsThrough ?? 0))) continue;
      cells.push({ week: w, kind: w === byeWeek ? "bye" : "out", points: 0, level: 0, best: false });
      continue;
    }
    const share = top > 0 ? points / top : 0;
    const level = share >= 0.75 ? 3 : share >= 0.5 ? 2 : share >= 0.25 ? 1 : 0;
    cells.push({ week: w, kind: "game", points, level, best: top > 0 && points === top });
  }
  const total = games.reduce((s, x) => s + x.points, 0);
  return {
    cells,
    totals: { games: games.length, points: Math.round(total * 100) / 100, perGame: games.length ? total / games.length : 0 },
  };
}

/** "CHI" at home, "@MIN" away, "Bye" with no game. */
export function opponentLabel(g: { opponent: string | null; home: boolean | null }): string {
  if (!g.opponent) return "Bye";
  return g.home === false ? `@${g.opponent}` : g.opponent;
}

export const MATCHUP_WORD = { easy: "Easy", fair: "Fair", tough: "Tough" } as const;

const USAGE: Record<Usage["key"], { label: string; full: number }> = {
  snaps: { label: "Snaps", full: 1 },
  carries: { label: "Carries a game", full: 25 },
  targets: { label: "Targets a game", full: 12 },
  red_zone: { label: "Red zone touches", full: 6 },
};

export interface UsageTile {
  key: Usage["key"];
  label: string;
  value: string;
  /** Last 3 games minus his season; snaps in percentage points. */
  change: number;
  changeText: string;
  /** 0-1 for the small bar. */
  fill: number;
}

export function usageTiles(usage: readonly Usage[]): UsageTile[] {
  return usage.map((u) => {
    const snaps = u.key === "snaps";
    const change = snaps ? Math.round((u.recent - u.season) * 100) : Math.round((u.recent - u.season) * 10) / 10;
    return {
      key: u.key,
      label: USAGE[u.key].label,
      value: snaps ? `${Math.round(u.recent * 100)}%` : f1(u.recent),
      change,
      changeText: snaps ? String(Math.abs(change)) : f1(Math.abs(change)),
      fill: Math.min(1, u.recent / USAGE[u.key].full),
    };
  });
}
