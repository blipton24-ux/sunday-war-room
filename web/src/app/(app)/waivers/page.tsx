"use client";

import { TrendingUp } from "lucide-react";
import { useCallback, useState } from "react";

import { useLeague } from "@/components/league-context";
import { useIsDesktop } from "@/components/player/player-sheet";
import { Gate, TitleRow } from "@/components/screen";
import { EmptyState } from "@/components/ui/primitives";
import { CallCard, TeamSet, WaiverPanel, WaiverRows, WaiverSheet } from "@/components/waivers";
import type { Schemas } from "@/lib/api/client";
import { useRankValues, useWaivers, type WaiverHorizon } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { rulesLine, splitWaivers, waiverLink } from "@/lib/waivers";

type Waivers = Schemas["WaiversOut"];
type Row = Schemas["WaiverPlayer"];

export default function WaiversPage() {
  const { leagueId } = useLeague();
  // Opens on this week (ADR-145, amending ADR-140).
  const [horizon, setHorizon] = useState<WaiverHorizon>("week");
  const waivers = useWaivers(leagueId, horizon);

  return (
    // Desktop: a fixed-height area under the score strip, so the list and the player panel scroll
    // on their own (the same frame as Lineup).
    <div className="flex flex-col gap-4 lg:h-[calc(100dvh-8rem)]">
      <TitleRow title="Waivers" />
      <Gate query={waivers}>
        {(w) => <WaiversView w={w} horizon={horizon} onHorizon={setHorizon} leagueId={leagueId} />}
      </Gate>
    </div>
  );
}

function WaiversView({
  w,
  horizon,
  onHorizon,
  leagueId,
}: {
  w: Waivers;
  horizon: WaiverHorizon;
  onHorizon: (h: WaiverHorizon) => void;
  leagueId: number | null;
}) {
  const desktop = useIsDesktop();
  // The tapped player's id for this league only; his row is looked up on each render, so the
  // sheet never shows a player who left the list (the horizon switch changes it).
  const [tapped, setTapped] = useState<{ id: number; leagueId: number | null } | null>(null);
  const close = useCallback(() => setTapped(null), []);
  const tap = useCallback((r: Row) => setTapped({ id: r.player.player_id, leagueId }), [leagueId]);

  const { call, bench } = splitWaivers(w.players);
  const open =
    tapped && tapped.leagueId === leagueId ? (w.players.find((p) => p.player.player_id === tapped.id) ?? null) : null;
  // Desktop: the right column opens on the best add (ADR-143).
  const shown = open ?? (desktop && w.ready ? (call ?? bench[0] ?? null) : null);
  const selected = desktop ? shown?.player.player_id : undefined;
  const week = w.week;

  return (
    <div
      className={cn(
        "lg:min-h-0 lg:flex-1",
        shown && "lg:grid lg:grid-cols-[minmax(0,1fr)_420px] lg:grid-rows-[minmax(0,1fr)] lg:gap-8",
      )}
    >
      <div
        data-testid="waivers-column"
        className="flex min-w-0 flex-col gap-4 lg:-mx-1 lg:h-full lg:overflow-y-auto lg:overscroll-contain lg:px-1 lg:pb-2 lg:scrollbar-none [&>*]:shrink-0"
      >
        <p className="-mt-1 text-[0.84rem] leading-snug text-ink-lo">{rulesLine(w)}</p>
        <HorizonSwitch value={horizon} onChange={onHorizon} />
        <WaiverBody w={w} selected={selected} onOpen={tap} />
      </div>
      {shown && leagueId != null && desktop && (
        <WaiverPanel key={shown.player.player_id} player={shown.player} leagueId={leagueId} week={week} />
      )}
      {open && leagueId != null && !desktop && (
        <WaiverSheet player={open.player} leagueId={leagueId} week={week} onClose={close} />
      )}
    </div>
  );
}

function HorizonSwitch({ value, onChange }: { value: WaiverHorizon; onChange: (h: WaiverHorizon) => void }) {
  const options: [WaiverHorizon, string][] = [
    ["week", "This Week"],
    ["ros", "Rest of Season"],
  ];
  return (
    <div role="group" aria-label="Value over" className="flex max-w-[340px] rounded-full border border-line bg-raised p-[3px]">
      {options.map(([key, label]) => (
        <button
          key={key}
          type="button"
          aria-pressed={value === key}
          onClick={() => onChange(key)}
          className={cn(
            "min-h-11 flex-1 rounded-full px-3 text-sm font-bold text-ink-lo transition-colors",
            value === key && "bg-overlay text-ink shadow-card",
          )}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

function WaiverBody({
  w,
  selected,
  onOpen,
}: {
  w: Waivers;
  selected: number | undefined;
  onOpen: (r: Row) => void;
}) {
  const { league, leagueId } = useLeague();
  const ranks = useRankValues(leagueId);
  if (!w.ready) {
    return (
      <EmptyState icon={TrendingUp} title="Projecting free agents">
        Free agents are projected after each sync. Refresh the league, or check back in a minute.
      </EmptyState>
    );
  }
  const { call, lineup, bench } = splitWaivers(w.players);
  if (!call && bench.length === 0) return <TeamSet week={w.horizon === "week"} />;
  const week = w.horizon === "week";
  const platform = league?.platform ?? "";
  const href = league ? waiverLink(league) : null;
  return (
    <div>
      {call && (
        <CallCard
          row={call}
          w={w}
          platform={platform}
          href={href}
          ranked={ranks.get(call.player.player_id)}
          selected={selected === undefined ? undefined : selected === call.player.player_id}
          onOpen={onOpen}
        />
      )}
      <WaiverRows
        title="Improve your lineup"
        rows={lineup}
        ranks={ranks}
        platform={platform}
        href={href}
        selected={selected}
        onOpen={onOpen}
      />
      <WaiverRows
        title="Upgrade your bench"
        rows={bench}
        ranks={ranks}
        platform={platform}
        href={href}
        selected={selected}
        onOpen={onOpen}
        empty={`No free agent beats your bench by a point a week${week ? " this week" : ""}.`}
      />
      <p className="mt-3.5 text-center text-[0.8rem] text-ink-lo">{footnote(w)}</p>
    </div>
  );
}

/** What the numbers are: Scores and Adds follow the switch; Value is always rest of season. */
function footnote(w: Waivers): string {
  return `${span(w)} Value is 0 to 100 over the rest of the season.`;
}

function span(w: Waivers): string {
  if (w.horizon === "week") return `Scores and Adds are points in week ${w.week}.`;
  const weeks = w.horizon_weeks;
  if (weeks.length === 0) return "The season is over.";
  const span = `Scores and Adds are points a week over weeks ${weeks[0]}–${weeks[weeks.length - 1]}`;
  return w.playoff_weeks.length ? `${span}, playoff weeks counting 1.5 times.` : `${span}.`;
}
