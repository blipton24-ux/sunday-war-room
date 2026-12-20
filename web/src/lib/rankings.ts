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

/** A new tier starts where the value drops this much from the player just above (ADR-151). */
export const TIER_DROP = 5;

/**
 * Tier number for each player id, over the whole league list in its order, so a filtered view
 * keeps each player's real tier. Players with no value get no tier.
 */
export function tiers<T extends { value: number | null; player: { player_id: number } }>(
  rows: T[],
): Map<number, number> {
  const out = new Map<number, number>();
  let tier = 1;
  let prev: number | null = null;
  for (const r of rows) {
    if (r.value == null) continue;
    if (prev != null && prev - r.value >= TIER_DROP) tier++;
    out.set(r.player.player_id, tier);
    prev = r.value;
  }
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
