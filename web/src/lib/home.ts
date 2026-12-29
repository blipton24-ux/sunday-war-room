/**
 * Home's words, numbers and order (ADR-118 to ADR-122). Pure, so it is unit-tested; the page
 * only lays them out.
 */
import type { Schemas } from "@/lib/api/client";
import { f1, kickoffLabel, lastName, timeAgo } from "@/lib/format";
import { isOut } from "@/lib/insights";

type Gauges = Schemas["HomeGauges"];
type League = Schemas["HomeLeague"];
type Recap = Schemas["HomeRecap"];

export type SectionKey = "gauges" | "now" | "others" | "improve" | "news" | "recap";

/** Phone order (ADR-121): Sunday puts the lineup first and the recap last; Monday and Tuesday
 * put last week and improving the team first. Other leagues come right after "Before kickoff"
 * when one of them has a deadline today, else at the bottom. */
export function phoneOrder({
  recapDay,
  otherUrgent,
}: {
  recapDay: boolean;
  otherUrgent: boolean;
}): SectionKey[] {
  const rest: SectionKey[] = recapDay
    ? ["recap", "improve", "news"]
    : ["improve", "news", "recap"];
  return otherUrgent
    ? ["gauges", "now", "others", ...rest]
    : ["gauges", "now", ...rest, "others"];
}

/** "1 swap", "2 swaps". */
export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

/** "6–3", "6–3–1". */
export function record(g: Pick<Gauges, "wins" | "losses" | "ties">): string {
  return `${g.wins}–${g.losses}${g.ties ? `–${g.ties}` : ""}`;
}

/** "1:00 pm" today, else "Sun 1:00 pm". */
export function timeLabel(iso: string, now: Date = new Date()): string {
  const t = new Date(iso);
  return t.toDateString() === now.toDateString()
    ? t.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })
    : kickoffLabel(iso);
}

/** "Hockenson is questionable". */
export function questionableTitle(q: Pick<Schemas["QuestionablePlanOut"], "player">): string {
  return `${lastName(q.player.name)} is ${(q.player.injury_status ?? "questionable").toLowerCase()}`;
}

export function ordinal(n: number): string {
  const tens = n % 100;
  const suffix =
    tens >= 11 && tens <= 13 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th");
  return `${n}${suffix}`;
}

export interface Gauge {
  title: string;
  value: string;
  caption: string;
  fill: number; // 0..1 of the half circle
  tone: "good" | "warn" | "ink";
  tick: number | null; // a mark on the dial (the playoff cut), 0..1
  label: string; // the whole gauge in words, for screen readers
  over?: "over" | "under"; // a small word above the number
  soft?: boolean; // a dashed arc: barely more than a guess
  trophy?: boolean;
  note?: string; // a line under the dials
}

/** A share as words: whole numbers, and never a flat 0 or 100 (ADR-177). */
function percent(p: number): { over?: "over" | "under"; value: string } {
  if (p > 0.99) return { over: "over", value: "99%" };
  if (p < 0.01) return { over: "under", value: "1%" };
  return { over: undefined, value: `${Math.round(p * 100)}%` };
}

/** In the playoffs and title odds lead; a team that missed them is still about the playoffs. */
function playingForTitle(odds: Gauges["odds"]): boolean {
  return !!odds?.in_playoffs && odds.result !== "missed";
}

/** The league's name over the dials, marked once its playoffs are on. */
export function leagueHeading(name: string, odds: Gauges["odds"]): string {
  return playingForTitle(odds) && !odds?.off_season ? `${name}, playoffs` : name;
}

/** The third dial: playoff odds, then title odds once the playoffs start (ADR-178, ADR-179). */
function oddsGauge(g: Gauges, rankFill: (rank: number) => number): Gauge {
  const wl = record(g);
  const cut = g.playoff_teams ? `top ${g.playoff_teams} make it` : null;
  const odds = g.odds;
  const dial = { tone: "ink" as const, tick: null, soft: false, trophy: false, note: undefined };

  // the record against the cut, for a league with no odds to show
  const standing = `${ordinal(g.place)} of ${g.teams}`;
  const plain = {
    ...dial,
    title: "Playoffs",
    value: wl,
    caption: cut ?? standing,
    fill: rankFill(g.place),
    // between the last team in and the first team out
    tick: g.playoff_teams && g.teams ? (g.teams - g.playoff_teams + 0.5) / g.teams : null,
  };
  const onScreen = `Playoffs: ${wl}, ${plain.caption}.`;
  const titled = playingForTitle(odds);
  const title = titled ? "Title odds" : "Playoff odds";
  const head = { ...dial, title, trophy: titled };

  // what is settled for good comes before anything about the odds
  if (odds?.result === "champion") {
    return {
      ...head,
      value: "Champion",
      over: undefined,
      caption: `record ${wl}`,
      fill: 1,
      label: `${title}: Champion. You won the title. Record ${wl}.`,
    };
  }
  if (odds?.result) {
    const [caption, why] =
      odds.result === "missed"
        ? ["missed", "You missed the playoffs."]
        : ["knocked out", `Knocked out in round ${odds.out_round}.`];
    return {
      ...head,
      value: "Out",
      caption: `${caption}, ${wl}`,
      fill: 0,
      label: `${title}: out. ${why} Record ${wl}.`,
    };
  }
  if (odds?.reason) {
    const note = `No odds: ${odds.reason}.`;
    return { ...plain, note, label: `${onScreen} ${note}` };
  }
  if (odds?.off_season) return { ...plain, label: onScreen };
  const share = titled ? odds?.title : odds?.playoffs;
  if (share == null) {
    return {
      ...head,
      value: "–",
      caption: `${wl}, not ready yet`,
      fill: 0,
      label: `${title}: not calculated yet. Odds show once they can be worked out. Record ${wl}.`,
    };
  }
  const early = !titled && g.wins + g.losses + g.ties === 0;
  const words = percent(share);
  const spoken = [words.over, words.value].filter(Boolean).join(" ");
  const line = early
    ? "No games yet. Everyone is close to even."
    : titled
      ? `You're in the playoffs. Record ${wl}.`
      : [`Record ${wl}.`, cut && `${cut.charAt(0).toUpperCase()}${cut.slice(1)}.`].filter(Boolean).join(" ");
  return {
    ...head,
    ...words,
    soft: early,
    caption: early ? `${wl}, too early` : `record ${wl}`,
    fill: words.over === "over" ? 1 : words.over === "under" ? 0.01 : share,
    label: `${title}: ${spoken}. ${line}`,
  };
}

export function gauges(g: Gauges): [Gauge, Gauge, Gauge] {
  const swaps = g.lineup_best == null ? 0 : g.lineup_slots - g.lineup_best;
  const caption = swaps === 0 ? "all set" : `${plural(swaps, "swap")} to make`;
  const lineup: Gauge =
    g.lineup_best == null
      ? { title: "Lineup", value: "–", caption: "no lineup yet", fill: 0, tone: "ink", tick: null,
          label: "Lineup: no lineup yet" }
      : {
          title: "Lineup",
          value: `${g.lineup_best}/${g.lineup_slots}`,
          caption,
          fill: g.lineup_slots ? g.lineup_best / g.lineup_slots : 0,
          tone: swaps === 0 ? "good" : "warn",
          tick: null,
          label: `Lineup: ${g.lineup_best}/${g.lineup_slots} slots at their best, ${caption}`,
        }; // prettier-ignore

  const rankFill = (rank: number) => (g.teams ? (g.teams - rank + 1) / g.teams : 0);
  const strength: Gauge = {
    title: "Strength",
    value: g.strength_rank == null ? "–" : ordinal(g.strength_rank),
    caption: g.strength_rank == null ? "not projected yet" : "rest of season",
    fill: g.strength_rank == null ? 0 : rankFill(g.strength_rank),
    tone: "ink",
    tick: null,
    label:
      g.strength_rank == null
        ? "Strength: not projected yet"
        : `Strength: ${ordinal(g.strength_rank)} of ${g.teams} for the rest of the season`,
  };

  return [lineup, strength, oddsGauge(g, rankFill)];
}

/** Why a swap helps, from the player who comes out: on bye, ruled out, or nothing to say. */
export function swapReason(
  out: Pick<Schemas["PlayerLine"], "name" | "game_status" | "injury_status"> | null | undefined,
): string | null {
  if (!out) return "Fills an empty spot";
  if (out.game_status === "bye") return `${lastName(out.name)} is on bye`;
  if (isOut(out.injury_status))
    return `${lastName(out.name)} is out`;
  return null;
}

/** The first of these kickoffs still ahead today (local date): when the swap locks. */
export function locksToday(
  kickoffs: readonly (string | null | undefined)[],
  now: Date = new Date(),
): string | null {
  const ahead = kickoffs
    .filter((k): k is string => !!k)
    .filter((k) => {
      const t = new Date(k);
      return t > now && t.toDateString() === now.toDateString();
    })
    .sort();
  return ahead[0] ?? null;
}

/** "Best call: starting Flowers over Vaki (+9.2)", else "Top scorer: Love (60.4)". */
export function recapLine(r: Recap): string | null {
  if (r.call_started && r.call_over && r.call_gain != null)
    return `Best call: starting ${lastName(r.call_started.name)} over ${lastName(r.call_over.name)} (+${f1(r.call_gain)})`;
  if (r.top_player && r.top_points != null)
    return `Top scorer: ${lastName(r.top_player.name)} (${f1(r.top_points)})`;
  return null;
}

const PROBLEM: Record<string, string> = {
  credentials_expired: "reconnect ESPN",
  espn_disconnected: "ESPN disconnected",
  team_not_chosen: "choose your team",
  not_synced: "first sync running",
};

/** One line for a league under "Other leagues": what is waiting, and its status color. */
export function otherLeagueLine(
  l: League,
  now: Date = new Date(),
): { text: string; tone: "good" | "warn" | "bad" } {
  if (l.problem) return { text: PROBLEM[l.problem] ?? "needs attention", tone: "bad" };
  if (l.swaps.length) return { text: `${plural(l.swaps.length, "swap")} to make`, tone: "warn" };
  const q = l.questionable[0];
  if (q) {
    const due = q.status_due ? `, ${timeLabel(q.status_due, now)}` : "";
    return { text: `${questionableTitle(q)}${due}`, tone: "warn" };
  }
  const ideas = +!!l.waiver + +!!l.trade;
  if (ideas) return { text: `${plural(ideas, "thing")} to look at`, tone: "warn" };
  return { text: "you're set", tone: "good" };
}

/** The waiver tip's second line: the gain, who goes and the bid, as sentences (ADR-142). */
export function waiverSub(w: Pick<Schemas["WaiverPlayer"], "gain_per_week" | "drop" | "bid_low" | "bid_high">): string {
  const first = `Adds ${f1(w.gain_per_week)} a week to your lineup.`;
  const bid =
    w.bid_low == null || w.bid_high == null
      ? null
      : w.bid_low === w.bid_high
        ? `bid $${w.bid_low}`
        : `bid $${w.bid_low}–${w.bid_high}`;
  const move = [w.drop ? `Drop ${lastName(w.drop.name)}` : null, bid].filter(Boolean).join(", ");
  return move ? `${first} ${move}.` : first;
}

export function tradeSub(t: Pick<Schemas["TradeIdeaOut"], "other_team_name" | "my_change_per_week">): string {
  return `With ${t.other_team_name}, adds ${f1(t.my_change_per_week)} a week for you.`;
}

export function newsSub(player: { name: string }, published: string, now: Date = new Date()): string {
  return `${player.name}, reported by Rotowire ${timeAgo(published, now)}`;
}
