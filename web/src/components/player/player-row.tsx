"use client";

import { Lock } from "lucide-react";

import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, kickoffLabel } from "@/lib/format";
import { injuryLabel, isOut } from "@/lib/insights";
import type { RowTag } from "@/lib/lineup-call";
import { EMPTY_SPOT } from "@/lib/slots";
import { teamChipColor } from "@/lib/teams";

import { PlayerAvatar, SlotTag } from "./avatar";

type Line = Schemas["PlayerLine"];

/** A starting spot with nobody in it (ADR-154): the same row, nothing to open. */
export function EmptyRow({ slot }: { slot: string }) {
  return (
    <div className="flex min-h-[58px] items-center gap-3 px-3 py-[9px] text-[0.95rem] font-semibold text-ink-lo">
      <span className="relative size-[38px] shrink-0 rounded-full border-[1.5px] border-dashed border-line">
        <SlotTag slot={slot} />
      </span>
      {EMPTY_SPOT}
    </div>
  );
}

/**
 * A player row (DESIGN.md, ADR-125): avatar with slot tag, name, team chip and game, a verdict
 * tag only when the call changes him, and his number. Started games show a lock; tapping opens
 * the player sheet (ADR-098).
 */
export function PlayerRow({
  player,
  tag,
  selected,
  onOpen,
}: {
  player: Line;
  tag?: RowTag;
  selected?: boolean;
  onOpen: (player: Line) => void;
}) {
  const live = player.game_status === "in_progress";
  const final = player.game_status === "final";
  const out = !final && !live && isOut(player.injury_status);
  const injury = out ? null : injuryLabel(player.injury_status, player.projection?.p_play);
  const num = rowNumber(player, out);
  return (
    <button
      type="button"
      onClick={() => onOpen(player)}
      // Phone: the row opens a dialog. Desktop (`selected` is set): it picks the player shown in
      // the side panel, so it says which one is shown instead.
      aria-haspopup={selected === undefined ? "dialog" : undefined}
      aria-current={selected || undefined}
      className={cn(
        "flex min-h-[58px] w-full items-center gap-3 px-3 py-[9px] text-left transition-colors hover:bg-overlay",
        selected && "bg-overlay shadow-[inset_3px_0_0_var(--ink-hi)]",
      )}
    >
      <PlayerAvatar
        name={player.name}
        team={player.nfl_team}
        position={player.position}
        imageUrl={player.headshot_url}
        slot={player.slot}
        size={38}
      />
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[0.95rem] font-bold leading-tight">
          {player.name}
          {out && <span className="ml-1.5 text-[0.8rem] font-bold text-bad">Out</span>}
          {injury && <span className="ml-1.5 text-[0.8rem] font-bold text-warn">{injury}</span>}
        </span>
        <span className="mt-0.5 flex items-center gap-1.5 text-[0.8rem] leading-snug text-ink-lo">
          {player.nfl_team && <TeamChip team={player.nfl_team} />}
          <span className="truncate">{gameText(player)}</span>
          {(live || final) && <Lock aria-label="locked" className="size-3.5 shrink-0" strokeWidth={2.2} />}
        </span>
      </span>
      {tag && <VerdictTag tone={tag.tone} label={tag.label} />}
      <span className="shrink-0 text-right leading-[1.1]">
        {/* A finished score is Volt, so who has played stands out (ADR-145). */}
        <b className={cn("nums block text-[1.02rem]", live ? "font-extrabold" : "font-bold", final && "text-accent")}>
          {num.main}
        </b>
        <small className="nums block text-[0.72rem] text-ink-lo">{num.sub}</small>
      </span>
    </button>
  );
}

/** What the row's number shows: live points so far, final points, or the projection. */
function rowNumber(p: Line, out: boolean): { main: string; sub: string } {
  const proj = p.projection ? `proj ${f1(p.projection.points)}` : "";
  if (p.game_status === "final" && p.actual_points != null) return { main: f1(p.actual_points), sub: proj || "final" };
  if (p.game_status === "in_progress") return { main: f1(p.live_points ?? 0), sub: proj };
  if (p.game_status === "bye") return { main: "–", sub: "bye" };
  if (out) return { main: "–", sub: "out" };
  return { main: p.projection ? f1(p.projection.points) : "–", sub: "proj" };
}

/** "vs CHI · Sun 1:00 PM", "3rd 4:12", "vs CHI · Final", "Bye". */
function gameText(p: Line): string {
  if (p.game_status === "bye") return "Bye";
  const opp = p.opponent ?? "";
  if (p.game_status === "in_progress") return p.game_detail ? `${opp}, ${p.game_detail}` : `${opp}, Live`;
  if (p.game_status === "final") return `${opp}, Final`;
  const when = kickoffLabel(p.kickoff_at);
  return when ? `${opp}, ${when}` : opp;
}

/** DESIGN.md verdict tag: the word in a 1.5 px border of its status color, never a fill. */
export function VerdictTag({ tone, label }: RowTag) {
  const cls = { good: "text-good", bad: "text-bad", warn: "text-warn", muted: "text-ink-lo" }[tone];
  return (
    <span
      className={cn(
        "shrink-0 whitespace-nowrap rounded-sm border-[1.5px] border-current px-[5px] py-px font-display text-[0.62rem] font-extrabold tracking-[.02em]",
        cls,
      )}
    >
      {label}
    </span>
  );
}

/** The NFL team's code on its color (ADR-113): no league logos, readable at 0.62rem. */
export function TeamChip({ team }: { team: string }) {
  return (
    <span
      className="shrink-0 rounded-[3px] px-1 font-display text-[0.62rem] font-extrabold leading-[15px] text-white"
      style={{ backgroundColor: teamChipColor(team) }}
    >
      {team}
    </span>
  );
}
