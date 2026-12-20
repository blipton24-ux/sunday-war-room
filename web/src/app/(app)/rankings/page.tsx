"use client";

import { ListOrdered, Search, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useLeague } from "@/components/league-context";
import { PlayerAvatar } from "@/components/player/avatar";
import { useIsDesktop } from "@/components/player/player-sheet";
import { TeamChip } from "@/components/player/player-row";
import { Gate } from "@/components/screen";
import { EmptyState } from "@/components/ui/primitives";
import { WaiverPanel, WaiverSheet } from "@/components/waivers";
import type { Schemas } from "@/lib/api/client";
import { useRankings, type WaiverHorizon } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, signed } from "@/lib/format";
import { positionLabel, slotBg } from "@/lib/positions";
import {
  FILTERS,
  type Filter,
  filterRows,
  groupByTier,
  type Owner,
  OWNERS,
  ownerRows,
  searchRows,
  tiers,
  weekNumber,
} from "@/lib/rankings";

type Rankings = Schemas["RankingsOut"];
type Row = Schemas["RankedPlayer"];
type Ranked = Row & { rank: number };

const PAGE = 100;

/**
 * Rankings (ADR-090, ADR-146 to ADR-148, ADR-151): a reference list of every player, rest of
 * season by default, in tiers with headers that pin under the controls. Tapping a row opens the
 * player sheet; on desktop the sheet sits in the right column.
 */
export default function RankingsPage() {
  const { leagueId } = useLeague();
  const [horizon, setHorizon] = useState<WaiverHorizon>("ros");
  // Filters, search and the open sheet live here, outside Gate, so they survive the horizon
  // switch (Gate unmounts the list while the other horizon loads).
  const view = useViewState();
  const rankings = useRankings(leagueId, horizon);
  return (
    // Desktop: a fixed-height area under the score strip, so the list and the sheet scroll on
    // their own (the same frame as Waivers and Lineup).
    <div className="flex flex-col lg:h-[calc(100dvh-8rem)]">
      <Gate query={rankings}>
        {(r) => <RankingsView r={r} horizon={horizon} onHorizon={setHorizon} leagueId={leagueId} view={view} />}
      </Gate>
    </div>
  );
}

function useViewState() {
  const [filter, setFilter] = useState<Filter>("ALL");
  const [owner, setOwner] = useState<Owner>("all");
  const [query, setQuery] = useState("");
  const [shown, setShown] = useState(PAGE);
  const [tapped, setTapped] = useState<{ id: number; leagueId: number | null } | null>(null);
  return { filter, setFilter, owner, setOwner, query, setQuery, shown, setShown, tapped, setTapped };
}

function RankingsView({
  r,
  horizon,
  onHorizon,
  leagueId,
  view,
}: {
  r: Rankings;
  horizon: WaiverHorizon;
  onHorizon: (h: WaiverHorizon) => void;
  leagueId: number | null;
  view: ReturnType<typeof useViewState>;
}) {
  const desktop = useIsDesktop();
  const { filter, setFilter, owner, setOwner, query, setQuery, shown, setShown, tapped, setTapped } = view;
  const close = useCallback(() => setTapped(null), [setTapped]);

  // League-wide ranks and tiers, kept through every filter (ADR-147).
  const ranked = useMemo<Ranked[]>(() => r.players.map((p, i) => ({ ...p, rank: i + 1 })), [r.players]);
  const tierOf = useMemo(() => (r.horizon === "ros" ? tiers(r.players) : new Map<number, number>()), [r]);
  const rows = searchRows(ownerRows(filterRows(ranked, filter), owner), query);
  const plain = filter === "ALL" && owner === "all" && !query.trim();

  const open =
    tapped && tapped.leagueId === leagueId ? (r.players.find((p) => p.player.player_id === tapped.id) ?? null) : null;
  // Desktop: the right column opens on the top player.
  const sheet = open ?? (desktop && r.ready ? (rows[0] ?? null) : null);
  const selected = desktop ? sheet?.player.player_id : undefined;

  const changeKey = `${horizon}-${filter}-${owner}-${query}`;
  const reset = (fn: () => void) => {
    fn();
    setShown(PAGE);
  };
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // A new filter starts at the top of the list.
    if (desktop) scroller.current?.scrollTo({ top: 0 });
  }, [changeKey, desktop]);

  return (
    <div
      className={cn(
        "lg:min-h-0 lg:flex-1",
        sheet && "lg:grid lg:grid-cols-[minmax(0,1fr)_420px] lg:grid-rows-[minmax(0,1fr)] lg:gap-8",
      )}
    >
      <div
        ref={scroller}
        data-testid="rankings-column"
        className="relative flex min-w-0 flex-col lg:-mx-1 lg:h-full lg:px-1 lg:overflow-y-auto lg:overscroll-contain lg:scrollbar-none"
      >
        <Controls
          horizon={horizon}
          onHorizon={(h) => reset(() => onHorizon(h))}
          filter={filter}
          onFilter={(f) => reset(() => setFilter(f))}
          owner={owner}
          onOwner={(o) => reset(() => setOwner(o))}
          query={query}
          onQuery={(q) => reset(() => setQuery(q))}
          ros={r.horizon === "ros"}
          ready={r.ready}
        />
        {!r.ready ? (
          <EmptyState icon={ListOrdered} title="Projecting players">
            Players are projected after each sync. Refresh the league, or check back in a minute.
          </EmptyState>
        ) : (
          <List
            key={changeKey}
            r={r}
            rows={rows}
            shown={shown}
            onMore={() => setShown(shown + PAGE)}
            tierOf={tierOf}
            plain={plain}
            query={query}
            selected={selected}
            onOpen={(row) => setTapped({ id: row.player.player_id, leagueId })}
            onClearSearch={() => reset(() => setQuery(""))}
            onClearFilters={() =>
              reset(() => {
                setFilter("ALL");
                setOwner("all");
              })
            }
          />
        )}
      </div>
      {sheet && leagueId != null && desktop && (
        <WaiverPanel key={sheet.player.player_id} player={sheet.player} leagueId={leagueId} week={r.week} />
      )}
      {open && leagueId != null && !desktop && (
        <WaiverSheet player={open.player} leagueId={leagueId} week={r.week} onClose={close} />
      )}
    </div>
  );
}

/* ---------- controls: pinned under the score strip ---------- */

function Controls({
  horizon,
  onHorizon,
  filter,
  onFilter,
  owner,
  onOwner,
  query,
  onQuery,
  ros,
  ready,
}: {
  horizon: WaiverHorizon;
  onHorizon: (h: WaiverHorizon) => void;
  filter: Filter;
  onFilter: (f: Filter) => void;
  owner: Owner;
  onOwner: (o: Owner) => void;
  query: string;
  onQuery: (q: string) => void;
  ros: boolean;
  ready: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [lifted, setLifted] = useState(false);
  useEffect(() => {
    // Its height as --controls-h, so the tier headers pin just under it.
    const el = box.current;
    if (!el) return;
    const set = () => el.parentElement?.style.setProperty("--controls-h", `${el.offsetHeight}px`);
    const ro = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(set);
    ro?.observe(el);
    set();
    // A soft shadow once the list has scrolled under the controls.
    const scroller = el.parentElement;
    const onScroll = () => {
      const top =
        scroller && scroller.scrollHeight > scroller.clientHeight && getComputedStyle(scroller).overflowY === "auto"
          ? scroller.scrollTop
          : window.scrollY;
      setLifted(top > 2);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    scroller?.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      ro?.disconnect();
      window.removeEventListener("scroll", onScroll);
      scroller?.removeEventListener("scroll", onScroll);
    };
  }, []);

  return (
    <div
      ref={box}
      className={cn(
        "sticky top-[var(--header-h,57px)] z-20 -mx-4 -mt-3.5 bg-page px-4 pt-3.5 transition-shadow duration-200 ease-[cubic-bezier(0.16,1,0.3,1)] lg:top-0 lg:mx-0 lg:mt-0 lg:px-0 lg:pt-1",
        lifted && "shadow-[0_1px_0_var(--line),0_8px_12px_-10px_rgba(0,0,0,.3)]",
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
        <h1 className="page-title">Rankings</h1>
        <Switch
          label="Rank by"
          value={horizon}
          onChange={onHorizon}
          options={[
            ["ros", "Rest of season"],
            ["week", "This week"],
          ]}
        />
      </div>
      <div className="mt-2 flex flex-col gap-1 lg:flex-row lg:flex-wrap lg:items-center lg:gap-x-3 lg:gap-y-2">
        <label className="flex h-11 min-w-0 flex-1 items-center lg:min-w-[220px] gap-2 rounded-md border border-line bg-raised pl-3 text-ink-lo transition-colors focus-within:border-ink focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink">
          <Search className="size-[18px] shrink-0" aria-hidden />
          <input
            ref={input}
            value={query}
            onChange={(e) => onQuery(e.target.value)}
            placeholder="Search players"
            aria-label="Search players"
            className="h-full min-w-0 flex-1 bg-transparent text-base text-ink outline-none placeholder:text-ink-lo"
          />
          <button
            type="button"
            aria-label="Clear search"
            onClick={() => {
              onQuery("");
              input.current?.focus();
            }}
            className={cn("grid size-11 shrink-0 place-items-center", !query && "invisible")}
          >
            <span className="grid size-[22px] place-items-center rounded-full border border-line bg-page text-ink">
              <X className="size-3.5" aria-hidden />
            </span>
          </button>
        </label>
        <Switch label="Owner" value={owner} onChange={onOwner} options={OWNERS} className="lg:order-last" />
      </div>
      <div
        role="group"
        aria-label="Position"
        className="-mx-4 flex gap-2 overflow-x-auto px-4 scrollbar-none lg:mx-0 lg:px-0"
      >
        {FILTERS.map(([key, text]) => (
          <button
            key={key}
            type="button"
            aria-pressed={filter === key}
            onClick={() => onFilter(key)}
            className="group flex h-12 shrink-0 items-center"
          >
            <span
              className={cn(
                "flex h-9 min-w-11 items-center justify-center gap-1.5 rounded-md border-[1.5px] border-line bg-raised px-3 text-[0.84rem] font-bold text-ink transition-[background-color,color,border-color,transform] duration-150 group-active:scale-[0.97]",
                filter === key && "border-ink bg-ink text-page",
              )}
            >
              {key !== "ALL" && key !== "FLEX" && <i aria-hidden className={cn("size-2 rounded-[2px]", slotBg(key))} />}
              {text}
            </span>
          </button>
        ))}
      </div>
      {ready && <ColumnLabels ros={ros} />}
    </div>
  );
}

function Switch<T extends string>({
  label,
  value,
  onChange,
  options,
  className,
}: {
  label: string;
  value: T;
  onChange: (v: T) => void;
  options: [T, string][];
  className?: string;
}) {
  return (
    <div
      role="group"
      aria-label={label}
      className={cn("flex shrink-0 rounded-md border border-line bg-raised p-0.5", className)}
    >
      {options.map(([key, text]) => (
        <button
          key={key}
          type="button"
          aria-pressed={value === key}
          onClick={() => onChange(key)}
          className={cn(
            "min-h-11 min-w-11 flex-auto whitespace-nowrap rounded-[4px] px-3 text-[0.84rem] font-bold text-ink-lo transition-colors duration-150",
            value === key && "bg-ink text-page",
          )}
        >
          {text}
        </button>
      ))}
    </div>
  );
}

// Rest of season: Value, then Over and Weekly on desktop. This week: one Points column, right-most.
const ROS_COLS = "grid-cols-[44px_40px_minmax(0,1fr)_56px] lg:grid-cols-[44px_40px_minmax(0,1fr)_56px_56px_64px]";
const WEEK_COLS = "grid-cols-[44px_40px_minmax(0,1fr)_56px]";
const cols = (ros: boolean) => (ros ? ROS_COLS : WEEK_COLS);

function ColumnLabels({ ros }: { ros: boolean }) {
  return (
    <div
      aria-hidden
      className={cn(
        "grid items-end gap-x-3 pb-2 pl-[7px] pr-[13px] pt-1 text-[0.8rem] font-semibold text-ink-lo",
        cols(ros),
        // The rows' right padding plus their 1 px border, so Points sits over the numbers.
        "lg:pr-[17px]",
      )}
    >
      <span className="text-center">Rank</span>
      <span />
      <span>Player</span>
      <span className="text-right">{ros ? "Value" : "Points"}</span>
      {ros && (
        <>
          <span className="hidden text-right lg:block">Over</span>
          <span className="hidden text-right lg:block">Weekly</span>
        </>
      )}
    </div>
  );
}

/* ---------- the list ---------- */

function List({
  r,
  rows,
  shown,
  onMore,
  tierOf,
  plain,
  query,
  selected,
  onOpen,
  onClearSearch,
  onClearFilters,
}: {
  r: Rankings;
  rows: Ranked[];
  shown: number;
  onMore: () => void;
  tierOf: Map<number, number>;
  plain: boolean;
  query: string;
  selected: number | undefined;
  onOpen: (row: Row) => void;
  onClearSearch: () => void;
  onClearFilters: () => void;
}) {
  const ros = r.horizon === "ros";
  const q = query.trim();
  if (rows.length === 0) {
    return q ? (
      <Empty
        title={`No player named "${q}"`}
        hint="Check the spelling, or search by last name."
        action="Clear search"
        onAction={onClearSearch}
      />
    ) : (
      <Empty
        title="No players here"
        hint="Try another position or owner."
        action="Clear filters"
        onAction={onClearFilters}
      />
    );
  }
  const page = rows.slice(0, shown);
  const groups = ros ? groupByTier(page, tierOf) : [{ tier: null, rows: page }];
  let n = 0;
  return (
    <div className="pb-2">
      {q && (
        <p className="px-0.5 pb-2 text-[0.8rem] text-ink-lo">
          <b className="font-bold text-ink">
            {rows.length} {rows.length === 1 ? "match" : "matches"}
          </b>{" "}
          for &quot;{q}&quot;. Ranks stay league-wide.
        </p>
      )}
      {groups.map((g, gi) => (
        <section
          key={`${g.tier}-${gi}`}
          aria-label={g.tier != null ? `Tier ${g.tier}` : undefined}
          className={cn(gi > 0 && "mt-1")}
        >
          {g.tier != null && (
            <h2 className="sticky top-[calc(var(--header-h,57px)+var(--controls-h,0px))] z-10 -mx-4 flex h-9 items-center gap-3 bg-page px-4 font-display text-[0.84rem] font-extrabold lg:top-[var(--controls-h,0px)] lg:mx-0 lg:px-0.5">
              Tier {g.tier}
              <span aria-hidden className="h-px flex-1 bg-line" />
            </h2>
          )}
          <ol className="overflow-hidden rounded-[10px] border border-line bg-raised">
            {g.rows.map((row) => (
              <RankRow
                key={row.player.player_id}
                row={row}
                ros={ros}
                top={ros && plain && row.rank === 1}
                selected={row.player.player_id === selected}
                delay={n++}
                onOpen={() => onOpen(row)}
              />
            ))}
          </ol>
        </section>
      ))}
      {rows.length > shown && (
        <button
          type="button"
          onClick={onMore}
          className="mt-3 flex h-11 w-full items-center justify-center rounded-md border-[1.5px] border-line bg-raised text-[0.84rem] font-bold active:bg-page"
        >
          Show more ({rows.length - shown} left)
        </button>
      )}
      <p className="mt-3 px-0.5 text-[0.8rem] text-ink-lo">
        {ros ? (
          <>
            <b className="font-bold text-ink">Value</b> 0 to 100, rest of season. Under it, points a week over the last
            starter at his position.
          </>
        ) : (
          <>
            <b className="font-bold text-ink">Scored</b> for players whose game has started (so far while it&apos;s
            live); <b className="font-bold text-ink">proj</b> for the rest. Week {r.week}.
          </>
        )}
      </p>
    </div>
  );
}

function Empty({
  title,
  hint,
  action,
  onAction,
}: {
  title: string;
  hint: string;
  action: string;
  onAction: () => void;
}) {
  return (
    <div className="mt-1 rounded-[10px] border border-line bg-raised px-4 pb-4 pt-5 text-center">
      <h2 className="text-[0.95rem] font-bold">{title}</h2>
      <p className="mt-1 text-[0.8rem] text-ink-lo">{hint}</p>
      <button
        type="button"
        onClick={onAction}
        className="mt-3 flex h-11 w-full items-center justify-center rounded-md border-[1.5px] border-line bg-raised text-[0.84rem] font-bold active:bg-page"
      >
        {action}
      </button>
    </div>
  );
}

function RankRow({
  row,
  ros,
  top,
  selected,
  delay,
  onOpen,
}: {
  row: Ranked;
  ros: boolean;
  top: boolean;
  selected: boolean;
  delay: number;
  onOpen: () => void;
}) {
  const p = row.player;
  const owner = row.is_mine ? "Your team" : (row.team_name ?? "Free agent");
  const big = top ? "text-[1.35rem]" : "text-[1.05rem]";
  const num = cn("nums font-sans font-extrabold leading-none", big);
  return (
    <li className="border-t border-line first:border-t-0">
      <button
        type="button"
        onClick={onOpen}
        aria-current={selected || undefined}
        style={delay < 12 ? { animationDelay: `${delay * 30}ms` } : undefined}
        className={cn(
          "relative grid w-full items-center gap-x-3 pl-1.5 pr-3 text-left transition-colors duration-150 hover:bg-overlay active:bg-overlay focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ink lg:pr-4",
          cols(ros),
          top ? "h-[72px]" : "h-[60px]",
          delay < 12 && "animate-fade-up",
          // Your players: the Volt edge, with an olive line beside it in light (ADR-151).
          row.is_mine &&
            "before:absolute before:inset-y-0 before:left-0 before:w-1 before:bg-brand before:shadow-[1px_0_0_var(--accent)]",
          selected && "z-[1] rounded-[9px] bg-overlay shadow-[inset_0_0_0_2px_var(--ink-hi)]",
        )}
      >
        <span className="flex flex-col items-center gap-1">
          <b className={num}>
            {row.rank}
            <span className="sr-only">.</span>
          </b>
          <span
            className={cn(
              "nums whitespace-nowrap rounded px-1 py-0.5 font-display text-[0.7rem] font-extrabold leading-none text-[#12140f]",
              slotBg(p.position ?? ""),
            )}
          >
            {positionLabel(p.position)} {row.position_rank}
          </span>
        </span>
        <span className="justify-self-center">
          <PlayerAvatar
            name={p.name}
            team={p.nfl_team}
            position={p.position}
            imageUrl={p.headshot_url}
            size={top ? 44 : 40}
          />
        </span>
        <span className="flex min-w-0 flex-col gap-1">
          <b className="truncate text-[0.95rem] font-bold leading-tight">{p.name}</b>
          <span className="flex min-w-0 items-center gap-1.5 text-[0.8rem] text-ink-lo">
            {p.nfl_team && <TeamChip team={p.nfl_team} />}
            <span className={cn("truncate", row.is_mine && "font-bold text-ink")}>{owner}</span>
            {p.injury_status && (
              <span className="shrink-0 rounded border-[1.5px] border-current px-1 font-display text-[0.7rem] font-extrabold leading-[14px] text-warn">
                {p.injury_status}
              </span>
            )}
          </span>
        </span>
        {ros ? (
          <>
            <span className="flex flex-col items-end gap-1">
              <b className={num}>{row.value ?? "--"}</b>
              <small className="nums text-[0.8rem] font-semibold leading-none text-ink-lo lg:hidden">
                {row.over_last_starter == null ? "" : signed(row.over_last_starter)}
              </small>
            </span>
            <span className="nums hidden text-right text-[0.9rem] font-semibold text-ink-lo lg:block">
              {row.over_last_starter == null ? "" : signed(row.over_last_starter)}
            </span>
            <span className="nums hidden text-right text-[0.9rem] font-semibold text-ink-lo lg:block">
              {f1(row.points_per_week)}
            </span>
          </>
        ) : (
          <WeekPoints row={row} num={num} />
        )}
      </button>
    </li>
  );
}

/** This week's one number: scored once his game has started, else the projection, with its word. */
function WeekPoints({ row, num }: { row: Row; num: string }) {
  const { points, word } = weekNumber(row);
  return (
    <span className="flex flex-col items-end gap-1" data-testid="week-points">
      <b className={num}>{f1(points)}</b>
      <small className="text-[0.8rem] font-semibold leading-none text-ink-lo">{word}</small>
    </span>
  );
}
