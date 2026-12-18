"use client";

import { TrendingUp } from "lucide-react";
import { useState } from "react";

import { useLeague } from "@/components/league-context";
import { Gate, TitleRow } from "@/components/screen";
import { EmptyState } from "@/components/ui/primitives";
import { CallCard, TeamSet, WaiverRows } from "@/components/waivers";
import type { Schemas } from "@/lib/api/client";
import { useWaivers, type WaiverHorizon } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { rulesLine, splitWaivers, waiverLink } from "@/lib/waivers";

type Waivers = Schemas["WaiversOut"];

export default function WaiversPage() {
  const { leagueId } = useLeague();
  const [horizon, setHorizon] = useState<WaiverHorizon>("ros");
  const waivers = useWaivers(leagueId, horizon);

  return (
    <Gate query={waivers}>
      {(w) => (
        <>
          <TitleRow title="Waivers" />
          <p className="-mt-1 text-[0.84rem] leading-snug text-ink-lo">{rulesLine(w)}</p>
          <HorizonSwitch value={horizon} onChange={setHorizon} />
          <WaiverBody w={w} />
        </>
      )}
    </Gate>
  );
}

function HorizonSwitch({ value, onChange }: { value: WaiverHorizon; onChange: (h: WaiverHorizon) => void }) {
  const options: [WaiverHorizon, string][] = [
    ["ros", "Rest of season"],
    ["week", "This week"],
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

function WaiverBody({ w }: { w: Waivers }) {
  const { league } = useLeague();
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
  return (
    <div>
      {call && <CallCard row={call} w={w} platform={league?.platform ?? ""} href={league ? waiverLink(league) : null} />}
      <WaiverRows title="Improve your lineup" rows={lineup} />
      <WaiverRows
        title="Upgrade your bench"
        rows={bench}
        empty={`No free agent beats your bench by a point a week${week ? " this week" : ""}.`}
      />
      <p className="mt-3.5 text-center text-[0.8rem] text-ink-lo">{footnote(w)}</p>
    </div>
  );
}

function footnote(w: Waivers): string {
  if (w.horizon === "week") return `Scores and Adds are points in week ${w.week}.`;
  const weeks = w.horizon_weeks;
  if (weeks.length === 0) return "The season is over.";
  const span = `Scores and Adds are points a week over weeks ${weeks[0]}–${weeks[weeks.length - 1]}`;
  return w.playoff_weeks.length ? `${span}, playoff weeks counting 1.5 times.` : `${span}.`;
}
