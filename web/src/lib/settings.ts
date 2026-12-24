/**
 * Settings, the parts that aren't React (Settings screen spec, ADR-161 to ADR-164): ESPN's four
 * states, the words on a league row and its panel, and which panel the desktop column shows.
 */
import { espnConnectPath } from "./espn";
import { platformName, timeAgo } from "./format";

export type EspnState = "none" | "connected" | "expired" | "disconnected";

export function espnState(platforms: readonly { platform: string; status: string }[]): EspnState {
  const status = platforms.find((p) => p.platform === "espn")?.status;
  if (status == null) return "none";
  if (status === "needs_reconnect") return "expired";
  return status === "disconnected" ? "disconnected" : "connected";
}

/** Someone who had a login goes straight back to the cookie step (that is what clears the state). */
export function espnConnectHref(state: EspnState): string {
  return state === "none" ? "/onboarding?platform=espn" : espnConnectPath();
}

interface LeagueFacts {
  platform: string;
  my_team_id: number | null;
  last_synced_at: string | null;
  sync_status: string | null;
  needs_reconnect: boolean;
  disconnected: boolean;
}

export type PauseReason = "expired" | "disconnected";

export function pauseReason(l: Pick<LeagueFacts, "needs_reconnect" | "disconnected">): PauseReason | null {
  if (!l.needs_reconnect) return null;
  return l.disconnected ? "disconnected" : "expired";
}

/**
 * What a paused league offers instead of Refresh, which would be accepted and then fail: the
 * cookie step, worded by why it paused. The same everywhere (Settings, More sheet, desktop menu).
 */
export function pauseAction(
  l: Pick<LeagueFacts, "needs_reconnect" | "disconnected">,
): { label: "Reconnect" | "Connect"; href: string } | null {
  const reason = pauseReason(l);
  if (!reason) return null;
  return { label: reason === "expired" ? "Reconnect" : "Connect", href: espnConnectPath() };
}

export function isSyncing(l: Pick<LeagueFacts, "sync_status">): boolean {
  return l.sync_status === "queued" || l.sync_status === "running";
}

/** The second line of the row's right-hand column. */
export function whenLabel(l: LeagueFacts, now: Date = new Date()): string {
  if (pauseReason(l)) return "Paused";
  if (isSyncing(l)) return "Syncing";
  return l.last_synced_at ? timeAgo(l.last_synced_at, now) : "Not synced";
}

/** The line under the league's name in its panel. */
export function panelLine(l: LeagueFacts, { now = new Date(), offline = false } = {}): string {
  const reason = pauseReason(l);
  const state = offline
    ? "you're offline"
    : reason
      ? `paused until you ${reason === "expired" ? "reconnect" : "connect"} ESPN`
      : isSyncing(l)
        ? "syncing"
        : l.last_synced_at
          ? `synced ${timeAgo(l.last_synced_at, now)}`
          : "not synced yet";
  return `${platformName(l.platform)}, ${state}`;
}

export type TeamsLoad =
  { state: "loading" } | { state: "failed" } | { state: "ready"; teams: readonly { id: number; name: string }[] };

/** The second line of a league row: the ESPN warning if there is one, else your team. */
export function teamLine(l: LeagueFacts, load: TeamsLoad): { text: string; warn: boolean } {
  const reason = pauseReason(l);
  if (reason) return { text: reason === "expired" ? "ESPN sign-in expired" : "ESPN disconnected", warn: true };
  if (load.state === "loading") return { text: "Loading your team…", warn: false };
  if (load.state === "failed") return { text: "Couldn't load your team", warn: true };
  if (load.teams.length === 0) return { text: "Teams not synced yet", warn: false };
  const mine = load.teams.find((t) => t.id === l.my_team_id);
  return mine ? { text: mine.name, warn: false } : { text: "Choose your team", warn: true };
}

/**
 * Loading, failed or ready, for one query. Data already on screen stays (ADR-099, ADR-100); a
 * first load that can't happen offline is paused by react-query rather than failed, so it counts
 * as failed too, never as an empty answer.
 */
export function loadState(q: { data: unknown; isError: boolean; fetchStatus: string }): "loading" | "failed" | "ready" {
  if (q.data !== undefined) return "ready";
  return q.isError || q.fetchStatus === "paused" ? "failed" : "loading";
}

export type Selection = number | "espn";

/** What the desktop's right column shows: the chosen row, else the first league. */
export function shownSelection(
  selected: Selection | null,
  leagueIds: readonly number[],
  espnOpens: boolean,
): Selection | null {
  if (selected === "espn" && espnOpens) return "espn";
  return typeof selected === "number" && leagueIds.includes(selected) ? selected : (leagueIds[0] ?? null);
}

/** Arrow keys, Home and End in a radio group; null for any other key. */
export function arrowTarget<T>(key: string, values: readonly T[], current: T): T | null {
  const at = values.indexOf(current);
  const n = values.length;
  const next: Record<string, number> = {
    ArrowRight: at + 1,
    ArrowDown: at + 1,
    ArrowLeft: at - 1,
    ArrowUp: at - 1,
    Home: 0,
    End: n - 1,
  };
  const to = next[key];
  return to === undefined ? null : (values[(to + n) % n] ?? null);
}
