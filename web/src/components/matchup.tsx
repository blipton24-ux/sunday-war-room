"use client";

/**
 * Matchup's parts (spec docs/Specs/Matchup-Screen.md; ADR-131 to ADR-134): the head to head as
 * mirrored rows in a clean card, the folded Benches, and Around the league. The scoreboard
 * itself lives in the score strip (`shell/grown-strip.tsx`). Widths follow the card, not the
 * window (container queries), because on desktop the league list takes a column beside it.
 */
import { ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";

import { StateTag } from "@/components/shell/state-tag";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, pct } from "@/lib/format";
import { benchOf, benchTotals, cellValue, rowLeader, rowSentence, shortName } from "@/lib/matchup";
import { slotLabel } from "@/lib/positions";

import { PlayerAvatar } from "./player/avatar";
import { TeamChip } from "./player/player-row";

type Matchup = Schemas["MatchupOut"];
type Line = Schemas["PlayerLine"];
type Game = Schemas["ScoreboardGame"];

const CARD = "overflow-hidden rounded-[10px] border border-line bg-raised";

/** One half of a row: the player's name and game, and his number. Opens his sheet. */
function Half({
  p,
  lead,
  right,
  onOpen,
}: {
  p: Line | undefined;
  lead: boolean;
  right?: boolean;
  onOpen: (p: Line) => void;
}) {
  if (!p) return <div aria-hidden className="min-h-[54px]" />;
  const c = cellValue(p);
  const number = (
    <span className={cn("w-[42px] shrink-0 leading-[1.1]", right ? "text-left" : "text-right")}>
      <b
        className={cn(
          "nums block font-sans text-[1.05rem]",
          lead ? "font-extrabold text-ink" : "font-semibold text-ink-lo",
          c.kind === "final" && "text-accent", // finished scores are Volt (ADR-145)
          c.kind === "upcoming" && "font-normal",
          c.kind === "upcoming" && lead && "font-semibold",
        )}
      >
        {c.value}
      </b>
      {c.sub && <small className="nums block whitespace-nowrap text-[0.7rem] text-ink-lo">{c.sub}</small>}
    </span>
  );
  const who = (
    <span className={cn("flex min-w-0 flex-1 items-center gap-2.5", right && "flex-row-reverse text-right")}>
      <span className="hidden shrink-0 @min-[28rem]:block">
        <PlayerAvatar
          name={p.name}
          team={p.nfl_team}
          position={p.position}
          imageUrl={p.headshot_url}
          size={34}
          mirror={right}
        />
      </span>
      <span className="min-w-0 flex-1 leading-tight">
        <span className="block truncate text-[0.88rem] font-bold">
          <span aria-hidden className="@min-[34rem]:hidden">
            {shortName(p)}
          </span>
          <span className="sr-only @min-[34rem]:not-sr-only">{p.name}</span>
        </span>
        <span className={cn("mt-0.5 flex items-center gap-1.5 text-[0.74rem] text-ink-lo", right && "justify-end")}>
          {!right && p.nfl_team && <TeamChip team={p.nfl_team} />}
          <span className="truncate">{p.opponent ?? "bye"}</span>
          {p.has_ball && <span aria-label="has the ball">●</span>}
          {right && p.nfl_team && <TeamChip team={p.nfl_team} />}
        </span>
      </span>
    </span>
  );
  return (
    <button
      type="button"
      onClick={() => onOpen(p)}
      aria-haspopup="dialog"
      className={cn(
        // Its own padded, rounded box, so the highlight never touches the number (ADR-145).
        "-mx-1 my-1 flex min-h-[56px] min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 text-left hover:bg-overlay/60",
        right && "flex-row-reverse",
      )}
    >
      {who}
      {number}
    </button>
  );
}

/** Rows side by side: the user's player on the left, the slot in the middle, the opponent's right. */
function Rows({
  a,
  b,
  slots,
  onOpen,
}: {
  a: readonly Line[];
  b: readonly Line[];
  slots?: readonly string[];
  onOpen: (p: Line) => void;
}) {
  const n = Math.max(a.length, b.length);
  return (
    <ul className="divide-y divide-line">
      {Array.from({ length: n }, (_, i) => {
        const pa = a[i];
        const pb = b[i];
        const lead = rowLeader(pa, pb);
        const slot = slots?.[i] ?? pa?.slot ?? pb?.slot ?? "";
        return (
          <li key={i}>
            <div
              role="group"
              aria-label={rowSentence(slotLabel(slot), pa, pb)}
              className="grid grid-cols-[minmax(0,1fr)_34px_minmax(0,1fr)] items-center gap-x-1.5 px-3"
            >
              <Half p={pa} lead={lead === "a"} onOpen={onOpen} />
              <span aria-hidden className="text-center font-display text-[0.72rem] font-extrabold tracking-[.04em] text-ink-lo">
                {slotLabel(slot)}
              </span>
              <Half p={pb} lead={lead === "b"} right onOpen={onOpen} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** The head to head: a heading line naming each side, then one mirrored row per starting slot. */
export function HeadToHead({
  matchup: m,
  userTeamId,
  onOpen,
}: {
  matchup: Matchup;
  userTeamId: number | null | undefined;
  onOpen: (p: Line) => void;
}) {
  const opp = m.opponent;
  if (!opp) return null;
  return (
    <section aria-label="Starters head to head" className={cn(CARD, "@container")}>
      <div className="flex min-h-[42px] items-center justify-between gap-3 border-b border-line px-3 font-display text-[0.9rem] font-extrabold">
        <span className="min-w-0 truncate">
          {m.me.name}
          {m.me.team_id === userTeamId && <small className="ml-1 font-sans text-[0.76rem] font-bold text-ink-lo">you</small>}
        </span>
        <span className="min-w-0 truncate text-right">
          {opp.name}
          {opp.team_id === userTeamId && <small className="ml-1 font-sans text-[0.76rem] font-bold text-ink-lo">you</small>}
        </span>
      </div>
      <Rows a={m.me.starters} b={opp.starters} onOpen={onOpen} />
    </section>
  );
}

/** Benches, folded: "Benches  You 23.0 · Riverside 14.5"; opens to mirrored rows (ADR-131). */
export function Benches({
  matchup: m,
  userTeamId,
  onOpen,
}: {
  matchup: Matchup;
  userTeamId: number | null | undefined;
  onOpen: (p: Line) => void;
}) {
  const opp = m.opponent;
  const mine = benchOf(m.me);
  const theirs = benchOf(opp ?? undefined);
  if (!opp || (mine.length === 0 && theirs.length === 0)) return null;
  const t = benchTotals(m);
  const name = (side: { name: string; team_id: number }) => (side.team_id === userTeamId ? "You" : side.name);
  return (
    <details className={cn(CARD, "group @container mt-3")}>
      <summary className="flex min-h-[44px] cursor-pointer list-none items-center gap-2 px-3 text-[0.9rem]">
        <b className="font-display font-extrabold">Benches</b>
        <span className="nums min-w-0 flex-1 truncate text-[0.84rem] text-ink-lo">
          {name(m.me)} {f1(t.mine)}, {name(opp)} {f1(t.theirs)}
          {t.projected && " (projected)"}
        </span>
        <ChevronDown aria-hidden className="size-4 shrink-0 text-ink-lo transition-transform group-open:rotate-180" />
      </summary>
      <div className="border-t border-line">
        <Rows a={mine} b={theirs} slots={Array.from({ length: Math.max(mine.length, theirs.length) }, () => "BN")} onOpen={onOpen} />
      </div>
    </details>
  );
}

/** The favored side's chance on its own line; the other line carries only its score. */
function GameRow({ g, onOpen }: { g: Game; onOpen: (teamId: number) => void }) {
  const upcoming = g.state === "upcoming";
  const showProjected = upcoming && (g.home.score ?? 0) + (g.away.score ?? 0) === 0;
  const hs = showProjected ? g.home.projected_total : (g.home.score ?? 0);
  const as = showProjected ? g.away.projected_total : (g.away.score ?? 0);
  const homeFavored = g.win_probability >= 0.5;
  const chance = pct(homeFavored ? g.win_probability : 1 - g.win_probability);
  const line = (name: string, score: number, leads: boolean, favored: boolean) => (
    <div className="flex items-baseline justify-between gap-2">
      <span className={cn("min-w-0 truncate text-[0.9rem]", leads ? "font-bold" : "font-medium text-ink-mid")}>{name}</span>
      <span className="nums flex shrink-0 items-baseline gap-2">
        <b className={cn("text-[0.95rem]", leads ? "font-extrabold" : "font-semibold text-ink-lo")}>{f1(score)}</b>
        <small className="w-9 text-right text-[0.76rem] text-ink-lo">
          {favored && (
            <>
              {chance}
              <span className="sr-only"> to win</span>
            </>
          )}
        </small>
      </span>
    </div>
  );
  return (
    <button
      type="button"
      onClick={() => onOpen(g.home.team_id)}
      className="flex min-h-[58px] w-full items-center gap-3 px-3 py-2 text-left hover:bg-overlay/60"
    >
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        {line(g.home.name, hs, hs > as, homeFavored)}
        {line(g.away.name, as, as > hs, !homeFavored)}
      </span>
      <span className="flex w-[52px] shrink-0 justify-end">
        <StateTag state={g.state === "upcoming" ? null : g.state} projected={showProjected} />
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-ink-lo" />
      <span className="sr-only">. Open matchup</span>
    </button>
  );
}

/** Around the league (ADR-132): every other matchup of the week; a tap opens it in this layout. */
export function AroundTheLeague({
  games,
  week,
  onOpen,
}: {
  games: readonly Game[];
  week: number;
  onOpen: (teamId: number) => void;
}) {
  const others = games.filter((g) => !g.mine);
  if (others.length === 0) return null;
  return (
    <section aria-label="Around the league" className={cn(CARD, "mt-3 lg:mt-0")}>
      <div className="flex min-h-[42px] items-center justify-between border-b border-line px-3 font-display text-[0.9rem] font-extrabold">
        Around the league
        <span className="font-sans text-[0.78rem] font-bold text-ink-lo">Week {week}</span>
      </div>
      <ul className="divide-y divide-line">
        {others.map((g) => (
          <li key={g.home.team_id}>
            <GameRow g={g} onOpen={onOpen} />
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Shown on another pair's matchup: one tap back to the user's own. */
export function BackToMine({ onBack }: { onBack: () => void }) {
  return (
    <button
      type="button"
      onClick={onBack}
      className="mb-1 flex min-h-11 items-center gap-1 self-start pr-3 text-[0.9rem] font-bold text-accent"
    >
      <ChevronLeft aria-hidden className="size-4" />
      Back to my matchup
    </button>
  );
}
