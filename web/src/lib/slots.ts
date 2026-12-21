/** Starting slots with nobody in them (ADR-154), shared by Lineup and Matchup. */
import type { Schemas } from "@/lib/api/client";

type Line = Schemas["PlayerLine"];

/** What an empty starting spot says. */
export const EMPTY_SPOT = "Nobody in this spot";

export interface SlotRow {
  slot: string;
  /** null: the spot is empty on this team's roster. */
  player: Line | null;
}

/**
 * One row per starting slot, in the league's order, with a gap where nobody is started. The
 * platform leaves an empty spot out of its starters, so without this a gap would pull every
 * later player up a row. A starter whose slot the league doesn't list goes last, never dropped.
 */
export function slotRows(slots: readonly string[], starters: readonly Line[]): SlotRow[] {
  const left = [...starters];
  const rows: SlotRow[] = slots.map((slot) => {
    const i = left.findIndex((p) => p.slot === slot);
    return { slot, player: i < 0 ? null : (left.splice(i, 1)[0] ?? null) };
  });
  return [...rows, ...left.map((p) => ({ slot: p.slot, player: p }))];
}
