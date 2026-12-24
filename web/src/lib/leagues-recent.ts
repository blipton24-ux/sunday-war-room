/**
 * The More sheet's league picker, the parts that aren't React: the order leagues were last used
 * on this device (beside swr.leagueId), who the picker offers, and the words on each league.
 */
import { timeAgo } from "./format";
import { isSyncing, pauseAction, pauseReason } from "./settings";

export const RECENT_KEY = "swr.recentLeagues";

/** A list longer than this gets a search box. */
export const SEARCH_OVER = 8;

/** The remembered ids, most recent first. Anything unreadable counts as nothing remembered. */
export function parseRecent(raw: string | null): number[] {
  try {
    const list: unknown = JSON.parse(raw ?? "[]");
    if (!Array.isArray(list)) return [];
    return [...new Set(list.filter((x): x is number => Number.isInteger(x) && x > 0))];
  } catch {
    return [];
  }
}

export function touchRecent(order: readonly number[], id: number, previous: number | null): number[] {
  if (id === previous) return [...order];
  const front = previous == null ? [id] : [id, previous];
  return [...front, ...order.filter((x) => !front.includes(x))];
}

export function orderByRecent<L extends { id: number }>(
  leagues: readonly L[],
  recent: readonly number[],
  currentId: number | null,
): L[] {
  const ids = currentId == null ? recent : [currentId, ...recent];
  const rank = (l: L) => {
    const at = ids.indexOf(l.id);
    return at === -1 ? ids.length : at;
  };
  return [...leagues].sort((a, b) => rank(a) - rank(b));
}

/**
 * `recent` is the other leagues the picker shows above the current one, last used at the bottom
 * (nearest the thumb). `more` asks for the "All N leagues" row.
 */
export function pickerFor<L extends { id: number }>(
  leagues: readonly L[],
  recent: readonly number[],
  currentId: number | null,
  shown: number,
): { all: L[]; recent: L[]; more: boolean } {
  const all = orderByRecent(leagues, recent, currentId);
  return { all, recent: all.slice(1, 1 + shown).reverse(), more: all.length > shown + 1 };
}

export function searchLeagues<L extends { name: string }>(leagues: readonly L[], text: string): L[] {
  const find = text.trim().toLowerCase();
  return leagues.filter((l) => l.name.toLowerCase().includes(find));
}

interface Facts {
  id: number;
  last_synced_at: string | null;
  sync_status: string | null;
  needs_reconnect: boolean;
  disconnected: boolean;
}

const synced = (at: string | null, now: Date) => (at ? `Synced ${timeAgo(at, now)}` : "Not synced yet");

export function rowState(l: Omit<Facts, "id">, now: Date): { line: string; tag: "SIGN IN" | null } {
  const reason = pauseReason(l);
  if (reason === "expired") return { line: "Sign-in expired", tag: "SIGN IN" };
  if (reason === "disconnected") return { line: "Paused, ESPN disconnected", tag: null };
  return { line: isSyncing(l) ? "Syncing…" : synced(l.last_synced_at, now), tag: null };
}

export interface HeadState {
  line: string;
  tone: "plain" | "warn" | "bad";
  /** The button beside the league. */
  label: "Refresh" | "Retry" | "Syncing" | "Sign in" | "Connect";
  kind: "refresh" | "reconnect";
  off: boolean;
  /** Where "reconnect" goes. */
  href?: string;
}

export function headState(
  l: Omit<Facts, "id">,
  {
    now,
    offline = false,
    busy = false,
    blocked = false,
  }: { now: Date; offline?: boolean; busy?: boolean; /** Some league is syncing. */ blocked?: boolean },
): HeadState {
  const paused = pauseAction(l);
  let state: HeadState = {
    line: synced(l.last_synced_at, now),
    tone: "plain",
    label: "Refresh",
    kind: "refresh",
    off: false,
  };
  if (paused) {
    state = {
      line: paused.label === "Reconnect" ? "ESPN sign-in expired" : "Paused, ESPN disconnected",
      tone: "warn",
      kind: "reconnect",
      off: false,
      href: paused.href,
      // The sheet's button says "Sign in" for an expired login (the approved mockup).
      label: paused.label === "Reconnect" ? "Sign in" : paused.label,
    };
  } else if (busy || isSyncing(l)) {
    state = { ...state, line: "Syncing…", label: "Syncing", off: true };
  } else if (l.sync_status === "failed") {
    state = { ...state, line: "Sync failed. Try again.", tone: "bad", label: "Retry" };
  }
  if (blocked && state.kind === "refresh") state = { ...state, off: true }; // one sync at a time
  return offline ? { ...state, line: "You're offline", tone: "plain", off: true } : state;
}

/** An expired ESPN sign-in in a league you aren't looking at. A deliberate disconnect is not one. */
export function signInNeededElsewhere(leagues: readonly Facts[], currentId: number | null): boolean {
  return leagues.some((l) => l.id !== currentId && pauseReason(l) === "expired");
}
