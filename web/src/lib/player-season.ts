/** The player sheet's season grid (ADR-150, ADR-152) and usage tiles, as plain data. */
import type { Schemas } from "@/lib/api/client";
import { f1 } from "@/lib/format";

type Game = Schemas["GameLine"];
type Upcoming = Schemas["UpcomingGame"];
type Usage = Schemas["UsageStat"];

/** The NFL regular season: the grid always shows every week, 3 rows of 6 (ADR-152). */
export const SEASON_WEEKS = 18;

export interface SeasonCell {
  week: number;
  /**
   * game: he played; bye: his team's bye; out: his team played and he didn't; next: a game still
   * to come (his projection and the matchup); none: nothing to show (before his first game, stats
   * not loaded yet, or no schedule).
   */
  kind: "game" | "bye" | "out" | "next" | "none";
  /** Points scored (game) or projected (next). */
  points: number | null;
  /** "CHI" or "@MIN" when known. */
  opponent: string | null;
  /** 0-3, darker for a bigger game (a share of his best week). */
  level: 0 | 1 | 2 | 3;
  matchup: Upcoming["matchup"];
  /** The week the app is on. */
  current: boolean;
}

export interface SeasonGrid {
  cells: SeasonCell[];
  totals: { games: number; points: number; perGame: number };
}

/**
 * One square for each of the 18 weeks (ADR-152): weeks before `week` show what he scored (or his
 * bye, or a game he missed); this week and later show the opponent, his projection and how that
 * defense does against his position. Weeks after `statsThrough` (stats not loaded yet) and before
 * his first game show nothing rather than a missed game. Once this week's game has started,
 * `now` (his points so far, then his score) turns this week's square into a played one.
 */
export function seasonGrid(
  games: readonly Game[],
  byeWeek: number | null | undefined,
  week: number,
  statsThrough: number | null | undefined = week - 1,
  comingUp: readonly Upcoming[] = [],
  now: number | null = null,
): SeasonGrid {
  const played = new Map(games.map((x) => [x.week, x]));
  const next = new Map(comingUp.map((x) => [x.week, x]));
  const top = Math.max(0, now ?? 0, ...games.map((x) => x.points));
  // Weeks before his first game (a late signing, a rookie's first weeks) show nothing.
  const first = games.length ? Math.min(...games.map((x) => x.week)) : week;
  const blank = { points: null, opponent: null, level: 0 as const, matchup: null };
  const cells: SeasonCell[] = [];
  for (let w = 1; w <= SEASON_WEEKS; w++) {
    const current = w === week;
    if (w >= week) {
      const u = next.get(w);
      if (!u) cells.push({ week: w, kind: w === byeWeek ? "bye" : "none", ...blank, current });
      else if (!u.opponent) cells.push({ week: w, kind: "bye", ...blank, current });
      else if (current && now != null)
        cells.push({
          week: w,
          kind: "game",
          ...blank,
          points: now,
          opponent: opponentLabel(u),
          level: levelOf(now, top),
          current,
        });
      else
        cells.push({
          week: w,
          kind: "next",
          ...blank,
          points: u.points,
          opponent: opponentLabel(u),
          matchup: u.matchup,
          current,
        });
      continue;
    }
    const g = played.get(w);
    if (!g) {
      const kind = w === byeWeek ? "bye" : w < first || w > (statsThrough ?? 0) ? "none" : "out";
      cells.push({ week: w, kind, ...blank, current });
      continue;
    }
    cells.push({
      week: w,
      kind: "game",
      points: g.points,
      opponent: g.opponent,
      level: levelOf(g.points, top),
      matchup: null,
      current,
    });
  }
  const total = games.reduce((sum, x) => sum + x.points, 0);
  return {
    cells,
    totals: {
      games: games.length,
      points: Math.round(total * 100) / 100,
      perGame: games.length ? total / games.length : 0,
    },
  };
}

/** 0-3: his points as a share of his best week, in quarters. */
function levelOf(points: number, top: number): 0 | 1 | 2 | 3 {
  const share = top > 0 ? points / top : 0;
  return share >= 0.75 ? 3 : share >= 0.5 ? 2 : share >= 0.25 ? 1 : 0;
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
