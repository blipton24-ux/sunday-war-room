/**
 * Things the screens show that are derived from API data on the client: injury tags, "out",
 * the "why this number" reasons, sorting points. Pure functions (unit tested), so every number
 * on screen traces back to an API field.
 */
import type { Schemas } from "@/lib/api/client";

import { f1 } from "./format";

type Line = Schemas["PlayerLine"];

/**
 * The injury tag on a player row (P4 step 10g): the status's first letter, with the chance he
 * plays when model 2.0.0 knows it ("Q · 64%"); null when he has no injury tag.
 * `status`: "Questionable", "Out", "IR"...; `pPlay`: 0-1, or null/undefined (model 1.0.0).
 */
export function injuryLabel(status: string | null | undefined, pPlay: number | null | undefined): string | null {
  if (!status) return null;
  const letter = status.slice(0, 1).toUpperCase();
  // a chance only when it adds something: unknown (1.0.0) or 0 (ruled out) shows the letter alone
  return pPlay != null && pPlay > 0 ? `${letter} · ${Math.round(pPlay * 100)}%` : letter;
}

/** Every status word the API uses for a player who won't play this week (Sleeper and ESPN). */
const OUT_STATUSES = new Set(["out", "ir", "injured reserve", "sus", "suspended", "pup", "nfi", "na"]);

export function isOut(status: string | null | undefined): boolean {
  return status != null && OUT_STATUSES.has(status.toLowerCase());
}

/** Labels for model 2.0.0's reasons (ADR-084). */
const REASON_LABEL: Record<string, string> = {
  role: "Role",
  efficiency: "Efficiency",
  team: "Team offense",
  matchup: "Matchup",
  vegas: "Scoring outlook",
  teammates: "Teammates",
  injury: "Injury & depth",
  history: "History",
};

/** Kickers and defenses read some reasons differently (ADR-088). */
const REASON_LABEL_BY_POSITION: Record<string, Record<string, string>> = {
  K: { role: "Kicking chances", efficiency: "Kick accuracy", matchup: "Setting" },
  DEF: { role: "Defense's form", matchup: "Opposing offense", team: "Own offense" },
};

const ARROWS: Record<number, string> = { 2: "↑↑", 1: "↑", [-1]: "↓", [-2]: "↓↓" };

export type Explanation = {
  headline: string;
  reasons: { key: string; arrow: string; up: boolean; label: string; note: string }[];
};

/**
 * Model 2.0.0's "why this number" (ADR-080, ADR-084): the total against his usual in points,
 * then each reason as an arrow and one fact, never points per reason. Null for model 1.0.0's
 * factors (they have no "usual" or "average" first entry). `position` picks the kicker and
 * defense wording of the reasons.
 */
export function explanation(
  points: number,
  factors: readonly Schemas["Factor"][],
  position?: string | null,
): Explanation | null {
  const labels = { ...REASON_LABEL, ...(REASON_LABEL_BY_POSITION[position ?? ""] ?? {}) };
  const [first, ...rest] = factors;
  if (!first || (first.name !== "usual" && first.name !== "average")) return null;
  const diff = points - first.value;
  const from = first.name === "usual" ? `usually ${f1(first.value)}` : `${lowerFirst(first.note.split(":")[0] ?? "")} (${f1(first.value)})`;
  const headline =
    Math.abs(diff) < 0.05 ? `${f1(points)}, same as ${from}` : `${f1(points)}, ${diff > 0 ? "up" : "down"} from ${from}`;
  return {
    headline,
    reasons: rest.map((f) => ({
      key: f.name,
      arrow: ARROWS[f.value] ?? "",
      up: f.value > 0,
      label: labels[f.name] ?? f.name,
      note: f.note,
    })),
  };
}

/** The number used for sorting and totals: actual if final, else the projection. */
export function bestPoints(p: Line): number {
  if (p.actual_points != null) return p.actual_points;
  if (p.game_status === "in_progress" && p.live_points != null) {
    return p.live_points + (p.projection?.points ?? 0) * (p.remaining_fraction ?? 1);
  }
  return p.projection?.points ?? 0;
}

export function winTone(p: number): "good" | "ok" | "bad" {
  return p >= 0.6 ? "good" : p >= 0.4 ? "ok" : "bad";
}

/** Starters whose games aren't final yet. */
export function stillToPlay(lines: readonly Line[]): number {
  return lines.filter((p) => p.game_status === "upcoming" || p.game_status === "in_progress").length;
}

function lowerFirst(s: string): string {
  return s.slice(0, 1).toLowerCase() + s.slice(1);
}
