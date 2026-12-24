import { describe, expect, it } from "vitest";

import {
  headState,
  orderByRecent,
  parseRecent,
  pickerFor,
  rowState,
  searchLeagues,
  signInNeededElsewhere,
  touchRecent,
} from "./leagues-recent";

const now = new Date("2026-11-01T12:00:00Z");
const league = (id: number, over: object = {}) => ({
  id,
  name: `League ${id}`,
  last_synced_at: "2026-11-01T11:58:00Z",
  sync_status: null as string | null,
  needs_reconnect: false,
  disconnected: false,
  ...over,
});
const leagues = (n: number) => Array.from({ length: n }, (_, i) => league(i + 1));
const ids = (l: { id: number }[]) => l.map((x) => x.id);

describe("remembered order", () => {
  it("survives missing, corrupt or wrong-shaped data", () => {
    for (const raw of [null, "", "nope{", "7", '{"a":1}', '"x"']) expect(parseRecent(raw)).toEqual([]);
    expect(parseRecent('[3,"4",null,-1,2.5,3,5]')).toEqual([3, 5]);
  });

  it("puts the league you pick first and the one you left second", () => {
    expect(touchRecent([5, 2], 2, 9)).toEqual([2, 9, 5]);
    expect(touchRecent([], 4, null)).toEqual([4]);
    expect(touchRecent([4, 1], 4, 4)).toEqual([4, 1]);
  });

  it("lists the current league, then the recent ones still followed, then the rest", () => {
    expect(ids(orderByRecent(leagues(5), [99, 4, 2], 3))).toEqual([3, 4, 2, 1, 5]);
    expect(ids(orderByRecent(leagues(2), [], null))).toEqual([1, 2]);
  });
});

describe("pickerFor", () => {
  it("offers nothing extra with one league", () => {
    expect(pickerFor(leagues(1), [], 1, 3)).toMatchObject({ recent: [], more: false });
  });

  it("shows up to three others with no All row for two to four leagues", () => {
    const four = pickerFor(leagues(4), [2, 3], 1, 3);
    expect(ids(four.recent)).toEqual([4, 3, 2]); // the last one used sits nearest the thumb
    expect(four.more).toBe(false);
  });

  it("adds All from five leagues, keeping three recents", () => {
    const five = pickerFor(leagues(5), [5], 1, 3);
    expect(ids(five.recent)).toEqual([3, 2, 5]);
    expect(five.more).toBe(true);
    expect(ids(five.all)).toEqual([1, 5, 2, 3, 4]);
  });
});

it("searches names without caring about case", () => {
  const list = [league(1, { name: "Office League" }), league(2, { name: "Cousins Cup" })];
  expect(ids(searchLeagues(list, "  cUP "))).toEqual([2]);
  expect(ids(searchLeagues(list, ""))).toEqual([1, 2]);
});

describe("row and head states", () => {
  it("words a row", () => {
    expect(rowState(league(1), now)).toEqual({ line: "Synced 2m ago", tag: null });
    expect(rowState(league(1, { last_synced_at: null }), now).line).toBe("Not synced yet");
    expect(rowState(league(1, { sync_status: "running" }), now).line).toBe("Syncing…");
    expect(rowState(league(1, { needs_reconnect: true }), now)).toEqual({ line: "Sign-in expired", tag: "SIGN IN" });
    expect(rowState(league(1, { needs_reconnect: true, disconnected: true }), now)).toEqual({
      line: "Paused, ESPN disconnected",
      tag: null,
    });
  });

  const head = (over: object, more: object = {}) => headState(league(1, over), { now, ...more });

  it("words the current league and what its button does", () => {
    expect(head({})).toEqual({ line: "Synced 2m ago", tone: "plain", label: "Refresh", kind: "refresh", off: false });
    expect(head({ sync_status: "queued" })).toMatchObject({ line: "Syncing…", label: "Syncing", off: true });
    expect(head({}, { busy: true })).toMatchObject({ line: "Syncing…", off: true });
    // Another league is syncing: one at a time, and this one is not the one "Syncing".
    expect(head({}, { blocked: true })).toMatchObject({ line: "Synced 2m ago", label: "Refresh", off: true });
    expect(head({ needs_reconnect: true }, { blocked: true })).toMatchObject({ label: "Sign in", off: false });
    expect(head({ sync_status: "failed" })).toMatchObject({
      line: "Sync failed. Try again.",
      tone: "bad",
      label: "Retry",
      off: false,
    });
    expect(head({ needs_reconnect: true })).toMatchObject({
      line: "ESPN sign-in expired",
      tone: "warn",
      label: "Sign in", // the approved mockup (p6-more-r2)
      kind: "reconnect",
    });
    expect(head({ needs_reconnect: true, disconnected: true })).toMatchObject({
      line: "Paused, ESPN disconnected",
      tone: "warn",
      label: "Connect",
      kind: "reconnect",
    });
    expect(head({ needs_reconnect: true }, { offline: true })).toMatchObject({ line: "You're offline", off: true });
  });

  it("flags an expired sign-in in another league, not a deliberate disconnect", () => {
    const expired = league(2, { needs_reconnect: true });
    expect(signInNeededElsewhere([league(1), expired], 1)).toBe(true);
    expect(signInNeededElsewhere([league(1), expired], 2)).toBe(false);
    expect(signInNeededElsewhere([league(2, { needs_reconnect: true, disconnected: true })], null)).toBe(false);
  });
});
