import { describe, expect, it } from "vitest";

import {
  pauseAction,
  arrowTarget,
  espnConnectHref,
  espnState,
  loadState,
  panelLine,
  pauseReason,
  shownSelection,
  teamLine,
  whenLabel,
} from "./settings";

const now = new Date("2026-12-24T12:00:00Z");
const league = {
  id: 1,
  platform: "espn",
  my_team_id: 5 as number | null,
  last_synced_at: "2026-12-24T11:56:00Z" as string | null,
  sync_status: "done" as string | null,
  needs_reconnect: false,
  disconnected: false,
};
const expired = { ...league, needs_reconnect: true };
const disconnected = { ...league, needs_reconnect: true, disconnected: true };

describe("espnState", () => {
  const espn = (status: string) => [{ platform: "espn", status }];
  it("tells the four states apart", () => {
    expect(espnState([])).toBe("none");
    expect(espnState([{ platform: "sleeper", status: "ok" }])).toBe("none");
    expect(espnState(espn("ok"))).toBe("connected");
    expect(espnState(espn("pending"))).toBe("connected");
    expect(espnState(espn("needs_reconnect"))).toBe("expired");
    expect(espnState(espn("disconnected"))).toBe("disconnected");
  });
  it("sends a returning login to the cookie step, a new one to the link step", () => {
    expect(espnConnectHref("none")).toBe("/onboarding?platform=espn");
    for (const s of ["connected", "expired", "disconnected"] as const) {
      expect(espnConnectHref(s)).toBe("/onboarding?platform=espn&cookies=1");
    }
  });
});

describe("league wording", () => {
  it("says why a league is paused", () => {
    expect(pauseReason(league)).toBeNull();
    expect(pauseReason(expired)).toBe("expired");
    expect(pauseReason(disconnected)).toBe("disconnected");
  });

  it("shows when it synced, unless it is paused or syncing", () => {
    expect(whenLabel(league, now)).toBe("4m ago");
    expect(whenLabel({ ...league, last_synced_at: null }, now)).toBe("Not synced");
    expect(whenLabel({ ...league, sync_status: "running" }, now)).toBe("Syncing");
    expect(whenLabel(disconnected, now)).toBe("Paused");
  });

  it("writes the panel's line", () => {
    expect(panelLine(league, { now })).toBe("ESPN, synced 4m ago");
    expect(panelLine({ ...league, sync_status: "queued" }, { now })).toBe("ESPN, syncing");
    expect(panelLine(expired, { now })).toBe("ESPN, paused until you reconnect ESPN");
    expect(panelLine(disconnected, { now })).toBe("ESPN, paused until you connect ESPN");
    expect(panelLine({ ...league, last_synced_at: null }, { now })).toBe("ESPN, not synced yet");
    expect(panelLine(league, { now, offline: true })).toBe("ESPN, you're offline");
  });
});

describe("teamLine", () => {
  const teams = [{ id: 5, name: "Waiver Wizards" }];
  it("names your team", () => {
    expect(teamLine(league, { state: "ready", teams })).toEqual({ text: "Waiver Wizards", warn: false });
  });
  it("puts the ESPN warning first", () => {
    expect(teamLine(expired, { state: "ready", teams })).toEqual({ text: "ESPN sign-in expired", warn: true });
    expect(teamLine(disconnected, { state: "loading" })).toEqual({ text: "ESPN disconnected", warn: true });
  });
  it("never passes a failed or empty team list off as no team", () => {
    expect(teamLine(league, { state: "loading" })).toEqual({ text: "Loading your team…", warn: false });
    expect(teamLine(league, { state: "failed" })).toEqual({ text: "Couldn't load your team", warn: true });
    expect(teamLine(league, { state: "ready", teams: [] })).toEqual({ text: "Teams not synced yet", warn: false });
  });
  it("asks for a team when none is chosen", () => {
    expect(teamLine({ ...league, my_team_id: null }, { state: "ready", teams })).toEqual({
      text: "Choose your team",
      warn: true,
    });
  });
});

describe("loadState", () => {
  const q = { data: undefined as number[] | undefined, isError: false, fetchStatus: "fetching" };
  it("keeps data on screen even when a later fetch failed", () => {
    expect(loadState({ ...q, data: [], isError: true })).toBe("ready");
  });
  it("is failed after an error, or when offline paused the first fetch", () => {
    expect(loadState({ ...q, isError: true })).toBe("failed");
    expect(loadState({ ...q, fetchStatus: "paused" })).toBe("failed");
    expect(loadState(q)).toBe("loading");
  });
});

describe("shownSelection (desktop column)", () => {
  it("shows the chosen league or ESPN, else the first league", () => {
    expect(shownSelection(null, [1, 2], true)).toBe(1);
    expect(shownSelection(2, [1, 2], true)).toBe(2);
    expect(shownSelection("espn", [1, 2], true)).toBe("espn");
    expect(shownSelection("espn", [1, 2], false)).toBe(1); // disconnected: no panel left
    expect(shownSelection(9, [1, 2], true)).toBe(1); // unfollowed
    expect(shownSelection(null, [], true)).toBeNull();
  });
});

describe("arrowTarget (theme radios)", () => {
  const values = ["system", "light", "dark"] as const;
  it("moves and wraps with the arrows, and ignores other keys", () => {
    expect(arrowTarget("ArrowRight", values, "system")).toBe("light");
    expect(arrowTarget("ArrowDown", values, "dark")).toBe("system");
    expect(arrowTarget("ArrowLeft", values, "system")).toBe("dark");
    expect(arrowTarget("ArrowUp", values, "dark")).toBe("light");
    expect(arrowTarget("Home", values, "dark")).toBe("system");
    expect(arrowTarget("End", values, "system")).toBe("dark");
    expect(arrowTarget("a", values, "system")).toBeNull();
  });
});

it("sends a paused league to the cookie step, worded by why it paused", () => {
  const href = "/onboarding?platform=espn&cookies=1";
  expect(pauseAction({ needs_reconnect: false, disconnected: false })).toBeNull();
  expect(pauseAction({ needs_reconnect: true, disconnected: false })).toEqual({ label: "Reconnect", href });
  expect(pauseAction({ needs_reconnect: true, disconnected: true })).toEqual({ label: "Connect", href });
});
