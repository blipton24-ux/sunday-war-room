/**
 * Things the screens show that are derived from API data on the client: the matchup
 * status chip, top performers, boom/bust labels. Pure functions (unit tested),
 * so every number on screen traces back to an API field.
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

/** Labels for model 2.0.0's reasons (ADR-084). */
export const REASON_LABEL: Record<string, string> = {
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
export const REASON_LABEL_BY_POSITION: Record<string, Record<string, string>> = {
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

/** What the player row's big number shows. */
export function headlinePoints(p: Line): { main: string; sub: string } {
  if (p.game_status === "bye") return { main: "--", sub: "on bye" };
  if (p.actual_points != null) {
    return { main: f1(p.actual_points), sub: p.projection ? `proj ${f1(p.projection.points)}` : "final" };
  }
  if (p.game_status === "in_progress" && p.live_points != null) {
    // Live (P2): points so far, and where he's heading with the time left.
    const left = (p.projection?.points ?? 0) * (p.remaining_fraction ?? 1);
    return { main: f1(p.live_points), sub: `heading to ${f1(p.live_points + left)}` };
  }
  if (!p.projection) return { main: "--", sub: "no projection" };
  return { main: f1(p.projection.points), sub: `${f1(p.projection.p10)}–${f1(p.projection.p90)}` };
}

/** The number used for sorting and totals: actual if final, else the projection. */
export function bestPoints(p: Line): number {
  if (p.actual_points != null) return p.actual_points;
  if (p.game_status === "in_progress" && p.live_points != null) {
    return p.live_points + (p.projection?.points ?? 0) * (p.remaining_fraction ?? 1);
  }
  return p.projection?.points ?? 0;
}

export type Vibe = "boom" | "bust" | null;

/** Boom: final score at or above the 90th percentile. Bust: at or below the 10th. */
export function vibe(p: Line): Vibe {
  if (p.actual_points == null || !p.projection) return null;
  if (p.actual_points >= p.projection.p90 && p.projection.p90 > 0) return "boom";
  if (p.actual_points <= p.projection.p10) return "bust";
  return null;
}

/** "Boom or bust" when the 80% range is wider than 1.2x the projection (mockup rule). */
export function rangeStyle(projection: Schemas["ProjectionOut"]): "steady" | "volatile" {
  if (projection.points <= 0) return "steady";
  return (projection.p90 - projection.p10) / projection.points > 1.2 ? "volatile" : "steady";
}

export interface Status {
  emoji: string;
  label: string;
  tone: "good" | "ok" | "bad";
}

/** The matchup status chip, from my win chance. */
export function matchupStatus(winProbability: number): Status {
  if (winProbability >= 0.75) return { emoji: "😎", label: "Cruising", tone: "good" };
  if (winProbability >= 0.55) return { emoji: "🙂", label: "Ahead", tone: "good" };
  if (winProbability > 0.45) return { emoji: "🤞", label: "Coin flip", tone: "ok" };
  if (winProbability > 0.25) return { emoji: "😬", label: "Behind", tone: "bad" };
  return { emoji: "🆘", label: "Long shot", tone: "bad" };
}

export function winTone(p: number): "good" | "ok" | "bad" {
  return p >= 0.6 ? "good" : p >= 0.4 ? "ok" : "bad";
}

export function topPerformers(lines: readonly Line[], n = 6): Line[] {
  return lines
    .filter((p) => p.game_status !== "bye" && (p.actual_points != null || p.projection))
    .toSorted((a, b) => bestPoints(b) - bestPoints(a))
    .slice(0, n);
}

function lowerFirst(s: string): string {
  return s.slice(0, 1).toLowerCase() + s.slice(1);
}
