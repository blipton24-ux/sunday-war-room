/** Rankings screen filters (P4 step 13d). Pure (unit tested). */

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

const FLEX = new Set(["RB", "WR", "TE"]);

/** The rows a filter shows, in the server's order (best first). */
export function filterRows<T extends { player: { position: string | null } }>(rows: T[], filter: Filter): T[] {
  if (filter === "ALL") return rows;
  if (filter === "FLEX") return rows.filter((r) => FLEX.has(r.player.position ?? ""));
  return rows.filter((r) => r.player.position === filter);
}
