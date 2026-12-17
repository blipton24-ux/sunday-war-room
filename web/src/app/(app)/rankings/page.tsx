"use client";

import { ListOrdered } from "lucide-react";
import { useState } from "react";

import { useLeague } from "@/components/league-context";
import { PlayerAvatar } from "@/components/player/avatar";
import { Gate, TitleRow } from "@/components/screen";
import { Chip, EmptyState } from "@/components/ui/primitives";
import type { Schemas } from "@/lib/api/client";
import { useRankings, type WaiverHorizon } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, signed } from "@/lib/format";
import { positionLabel, slotBg } from "@/lib/positions";
import { FILTERS, type Filter, filterRows } from "@/lib/rankings";

type Rankings = Schemas["RankingsOut"];
type Row = Schemas["RankedPlayer"];

const PAGE = 100;

export default function RankingsPage() {
  const { leagueId } = useLeague();
  const [horizon, setHorizon] = useState<WaiverHorizon>("ros");
  const [filter, setFilter] = useState<Filter>("ALL");
  const rankings = useRankings(leagueId, horizon);

  return (
    <Gate query={rankings}>
      {(r) => (
        <>
          <TitleRow title="Rankings" note={note(r)} />
          <Toggle
            label="Rank by"
            value={horizon}
            onChange={setHorizon}
            options={[
              ["ros", "Rest of season"],
              ["week", "This week"],
            ]}
          />
          <PositionFilter value={filter} onChange={setFilter} />
          <RankList key={`${horizon}-${filter}`} r={r} filter={filter} />
        </>
      )}
    </Gate>
  );
}

function note(r: Rankings): string {
  if (r.horizon === "week") return `week ${r.week} projection`;
  const w = r.horizon_weeks;
  return w.length
    ? `value 0–100 from points per week over the last starter, weeks ${w[0]}–${w[w.length - 1]}`
    : "season over";
}

function Toggle<T extends string>({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: T;
  onChange: (v: T) => void;
  options: [T, string][];
}) {
  return (
    <div role="group" aria-label={label} className="flex rounded-full bg-raised p-1">
      {options.map(([key, text]) => (
        <button
          key={key}
          type="button"
          aria-pressed={value === key}
          onClick={() => onChange(key)}
          className={cn(
            "min-h-11 flex-1 rounded-full px-3 text-sm font-bold text-ink-mid transition-colors",
            value === key && "bg-overlay text-ink",
          )}
        >
          {text}
        </button>
      ))}
    </div>
  );
}

function PositionFilter({ value, onChange }: { value: Filter; onChange: (f: Filter) => void }) {
  return (
    <div role="group" aria-label="Position" className="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-1">
      {FILTERS.map(([key, text]) => (
        <button
          key={key}
          type="button"
          aria-pressed={value === key}
          onClick={() => onChange(key)}
          className={cn(
            "min-h-9 shrink-0 rounded-full bg-raised px-3.5 text-sm font-bold text-ink-mid transition-colors",
            value === key && "bg-overlay text-ink",
          )}
        >
          {text}
        </button>
      ))}
    </div>
  );
}

function RankList({ r, filter }: { r: Rankings; filter: Filter }) {
  const [shown, setShown] = useState(PAGE);
  if (!r.ready) {
    return (
      <EmptyState icon={ListOrdered} title="Projecting players">
        Players are projected after each sync. Refresh the league, or check back in a minute.
      </EmptyState>
    );
  }
  const rows = filterRows(r.players, filter);
  const mixed = filter === "ALL" || filter === "FLEX";
  return (
    <>
      <ol className="flex flex-col gap-1.5">
        {rows.slice(0, shown).map((row, i) => (
          <RankRow key={row.player.player_id} row={row} rank={i + 1} mixed={mixed} ros={r.horizon === "ros"} />
        ))}
      </ol>
      {rows.length > shown && (
        <button
          type="button"
          onClick={() => setShown(shown + PAGE)}
          className="min-h-11 rounded-full bg-raised text-sm font-bold text-ink-mid"
        >
          Show more ({rows.length - shown} left)
        </button>
      )}
    </>
  );
}

function RankRow({ row, rank, mixed, ros }: { row: Row; rank: number; mixed: boolean; ros: boolean }) {
  const p = row.player;
  const owner = row.is_mine ? "Your team" : (row.team_name ?? "Free agent");
  return (
    <li className="flex items-center gap-3 rounded-[1.25rem] bg-raised py-2 pl-2 pr-3.5">
      <span className="nums w-7 shrink-0 text-center text-sm font-bold text-ink-lo">{rank}</span>
      <PlayerAvatar name={p.name} team={p.nfl_team} position={p.position} imageUrl={p.headshot_url} size={36} />
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          {mixed && (
            <span
              className={cn(
                "nums shrink-0 rounded-md px-1.5 py-0.5 text-[0.64rem] font-black text-[#0b1016]",
                slotBg(p.position ?? ""),
              )}
            >
              {positionLabel(p.position)} {row.position_rank}
            </span>
          )}
          <span className="truncate text-[0.95rem] font-semibold">{p.name}</span>
        </div>
        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[0.72rem] text-ink-lo">
          <span>
            {p.nfl_team ?? "FA"} · <span className={cn(row.is_mine && "font-bold text-ink")}>{owner}</span>
          </span>
          {p.injury_status && <Chip tone="warn">{p.injury_status}</Chip>}
        </div>
      </div>
      <div className="text-right">
        {ros ? (
          <>
            <div className="nums font-display text-lg font-extrabold">{row.value ?? "--"}</div>
            <div className="nums text-[0.68rem] text-ink-lo">
              {row.over_last_starter == null ? "" : `${signed(row.over_last_starter)} · `}
              {f1(row.points_per_week)}/wk
            </div>
          </>
        ) : (
          <div className="nums font-display text-lg font-extrabold">{f1(row.points_per_week)}</div>
        )}
      </div>
    </li>
  );
}
