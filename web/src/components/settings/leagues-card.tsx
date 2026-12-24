"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";

import type { Schemas } from "@/lib/api/client";
import { useTeams } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { platformName } from "@/lib/format";
import { loadState, pauseReason, type Selection, teamLine, whenLabel } from "@/lib/settings";

import { ListCard, ROW, SELECTED, TAP_ROW } from "./parts";

export function LeaguesCard({
  leagues,
  selected,
  desktop,
  online,
  onOpen,
}: {
  leagues: readonly Schemas["LeagueOut"][];
  /** Desktop: the row whose panel the right column shows. */
  selected: Selection | null;
  desktop: boolean;
  online: boolean;
  onOpen: (leagueId: number) => void;
}) {
  return (
    <ListCard>
      {leagues.length === 0 && <div className={cn(ROW, "text-sm text-ink-lo")}>No leagues yet.</div>}
      {leagues.map((l) => (
        <LeagueRow
          key={l.id}
          league={l}
          desktop={desktop}
          selected={desktop && selected === l.id}
          onOpen={() => onOpen(l.id)}
        />
      ))}
      {online ? (
        <Link href="/onboarding" className={cn(TAP_ROW, "font-bold text-accent")}>
          Add leagues
        </Link>
      ) : (
        <button type="button" disabled className={cn(TAP_ROW, "font-bold")}>
          Add leagues
        </button>
      )}
    </ListCard>
  );
}

function LeagueRow({
  league,
  desktop,
  selected,
  onOpen,
}: {
  league: Schemas["LeagueOut"];
  desktop: boolean;
  selected: boolean;
  onOpen: () => void;
}) {
  const teams = useTeams(league.id);
  const load = loadState(teams);
  const line = teamLine(league, load === "ready" ? { state: load, teams: teams.data! } : { state: load });
  const paused = pauseReason(league) != null;
  return (
    <button
      type="button"
      className={cn(TAP_ROW, selected && SELECTED)}
      onClick={onOpen}
      {...(desktop ? { "aria-pressed": selected } : { "aria-haspopup": "dialog" })}
    >
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        <span className="truncate text-[0.95rem] font-bold leading-tight">{league.name}</span>
        <span className={cn("truncate text-[0.8rem]", line.warn ? "font-bold text-warn" : "text-ink-lo")}>
          {line.text}
        </span>
      </span>
      <span className="nums flex shrink-0 flex-col gap-0.5 text-right text-[0.8rem] text-ink-lo">
        <span>{platformName(league.platform)}</span>
        <span className={cn(paused && "font-bold text-warn")}>{whenLabel(league)}</span>
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-ink-lo" />
    </button>
  );
}
