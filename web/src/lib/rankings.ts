/** Rankings screen: filters, owner, search and tiers (ADR-090, ADR-146 to ADR-148, ADR-151). Pure. */

export type Filter = "ALL" | "QB" | "RB" | "WR" | "TE" | "FLEX" | "K" | "DEF";

export const FILTERS: [Filter, string][] = [
  ["ALL", "All"],
  ["QB", "QB"],
  ["RB", "RB"],
  ["WR", "WR"],
  ["TE", "TE"],
  ["FLEX", "Flex"],
  ["K", "K"],
  ["DEF", "DST"],
];

export type Owner = "all" | "mine" | "free";

export const OWNERS: [Owner, string][] = [
  ["all", "All"],
  ["mine", "My team"],
  ["free", "Free agents"],
];

const FLEX = new Set(["RB", "WR", "TE"]);

/** The rows a filter shows, in the server's order (best first). */
export function filterRows<T extends { player: { position: string | null } }>(rows: T[], filter: Filter): T[] {
  if (filter === "ALL") return rows;
  if (filter === "FLEX") return rows.filter((r) => FLEX.has(r.player.position ?? ""));
  return rows.filter((r) => r.player.position === filter);
}

/** Who has him (ADR-147): everyone, the user's team, or nobody. */
export function ownerRows<T extends { is_mine: boolean; team_name: string | null }>(rows: T[], owner: Owner): T[] {
  if (owner === "mine") return rows.filter((r) => r.is_mine);
  if (owner === "free") return rows.filter((r) => !r.is_mine && r.team_name == null);
  return rows;
}

/** Lower case with accents removed, so "jose" finds "José". */
export function normalize(s: string): string {
  return s
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .trim();
}

/** Players whose name contains the typed text (ADR-148); empty text keeps everyone. */
export function searchRows<T extends { player: { name: string } }>(rows: T[], query: string): T[] {
  const q = normalize(query);
  return q ? rows.filter((r) => normalize(r.player.name).includes(q)) : rows;
}

/**
 * This week's one number (owner, 2026-12-20): points scored once his game has started ("so far"
 * while it is live), else the projection. A started game with no points yet (a free agent before
 * nflverse publishes) keeps the projection, labelled as one.
 */
export function weekNumber(row: {
  points_per_week: number;
  scored: number | null;
  game_state: "upcoming" | "live" | "final" | null;
}): { points: number; word: "scored" | "so far" | "proj" } {
  if (row.scored != null && row.game_state === "live") return { points: row.scored, word: "so far" };
  if (row.scored != null && row.game_state === "final") return { points: row.scored, word: "scored" };
  return { points: row.points_per_week, word: "proj" };
}

/**
 * Tiers are 10-point value bands (ADR-152): Tier 1 is 90-100, Tier 2 is 80-89, down to Tier 10 at
 * 0-9. The same value always means the same tier, in every league and every week. Players with no
 * value get no tier.
 */
export function tierOfValue(value: number): number {
  return Math.min(10, Math.max(1, 10 - Math.floor(Math.min(value, 99) / 10)));
}

export function tiers<T extends { value: number | null; player: { player_id: number } }>(
  rows: T[],
): Map<number, number> {
  const out = new Map<number, number>();
  for (const r of rows) if (r.value != null) out.set(r.player.player_id, tierOfValue(r.value));
  return out;
}

/**
 * Consecutive runs of rows in the same tier, for the section headers. A row with no tier (no
 * value) joins the run above it, so a tier is never split into two headers.
 */
export function groupByTier<T extends { player: { player_id: number } }>(
  rows: T[],
  tierOf: Map<number, number>,
): { tier: number | null; rows: T[] }[] {
  const groups: { tier: number | null; rows: T[] }[] = [];
  for (const r of rows) {
    const t = tierOf.get(r.player.player_id) ?? null;
    const last = groups[groups.length - 1];
    if (last && (last.tier === t || t == null)) last.rows.push(r);
    else groups.push({ tier: t, rows: [r] });
  }
  return groups;
}
