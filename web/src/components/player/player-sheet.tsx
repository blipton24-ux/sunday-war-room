"use client";

/**
 * The player sheet (ADR-098, ADR-127, ADR-128): range, reasons, last 5 games, news and what the
 * numbers mean. On a phone it slides up over the screen; on desktop it fills the right column.
 */
import { X } from "lucide-react";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import type { Schemas } from "@/lib/api/client";
import { usePlayerProjection, useRankValues } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, kickoffLabel, timeAgo } from "@/lib/format";
import { explanation } from "@/lib/insights";
import { MATCHUP_WORD, seasonGrid, usageTiles } from "@/lib/player-season";
import { positionLabel } from "@/lib/positions";
import { teamChipColor } from "@/lib/teams";

import { PlayerAvatar } from "./avatar";

type Line = Schemas["PlayerLine"];

const DESKTOP = "(min-width: 1024px)";

const FACTOR_LABEL: Record<string, string> = {
  baseline: "Recent form",
  opponent: "Opponent",
  role: "Role",
  depth: "Depth chart",
  injury: "Injury",
  bye: "Bye",
};

// One media query for the page, made on first use; module-level functions so React keeps one
// listener instead of re-subscribing on every render.
let desktopQuery: MediaQueryList | null = null;
const desktop = () => (desktopQuery ??= window.matchMedia(DESKTOP));
function subscribeDesktop(cb: () => void) {
  desktop().addEventListener("change", cb);
  return () => desktop().removeEventListener("change", cb);
}

/** True at desktop widths (ADR-104), where the sheet is a right-hand column. */
export function useIsDesktop(): boolean {
  return useSyncExternalStore(
    subscribeDesktop,
    () => desktop().matches,
    () => false,
  );
}

/** Phone: a modal sheet with a scrim, Close, Escape and swipe down. */
export function PlayerSheet({
  player,
  leagueId,
  week,
  onClose,
}: {
  player: Line;
  leagueId: number;
  week: number;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [drag, setDrag] = useState<{ start: number; dy: number } | null>(null);
  // Once touched, the entrance animation stays off: removing the inline `animation: none` at the
  // end of a drag would restart it and the sheet would slide up from the bottom again.
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    const back = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
      back?.focus();
    };
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50">
      <div className="animate-fade-in absolute inset-0 bg-scrim" onClick={onClose} aria-hidden />
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-label={player.name}
        tabIndex={-1}
        className="animate-sheet-up absolute inset-x-0 bottom-0 top-[max(48px,12vh)] overflow-y-auto overscroll-contain rounded-t-[16px] bg-raised px-4 pb-8 pt-[25px] shadow-[var(--pop)] outline-none"
        style={{
          ...(touched && { animation: "none", transition: drag ? "none" : "transform 200ms ease-out" }),
          ...(drag && { transform: `translateY(${Math.max(0, drag.dy)}px)` }),
        }}
      >
        {/* Swipe down on the top strip to close (ADR-098). 44px tall so a thumb finds it. */}
        <div
          className="absolute inset-x-0 top-0 z-10 h-11 touch-none"
          onPointerDown={(e) => {
            setTouched(true);
            setDrag({ start: e.clientY, dy: 0 });
          }}
          onPointerMove={(e) => drag && setDrag({ ...drag, dy: e.clientY - drag.start })}
          onPointerUp={() => {
            if (drag && drag.dy > 90) onClose();
            setDrag(null);
          }}
          onPointerCancel={() => setDrag(null)}
        >
          <div className="mx-auto mt-2 h-[5px] w-[38px] rounded-full bg-line" aria-hidden />
        </div>
        <PlayerSheetBody player={player} leagueId={leagueId} week={week} onClose={onClose} />
      </div>
    </div>
  );
}

/** Desktop: the same content as a panel in the right column. */
export function PlayerPanel({
  player,
  leagueId,
  week,
  onClose,
}: {
  player: Line;
  leagueId: number;
  week: number;
  /** Matchup shows a Close that brings its league list back; Lineup's panel is always open. */
  onClose?: () => void;
}) {
  return (
    // Fills its grid cell and scrolls on its own; the lineup beside it has its own scroll.
    <aside
      aria-label={player.name}
      className="scrollbar-none relative h-full overflow-y-auto overscroll-contain rounded-[10px] bg-raised px-4 pb-4 shadow-card"
    >
      {/* The team card runs to the panel's top edge, so it lines up with the card beside it. */}
      <PlayerSheetBody player={player} leagueId={leagueId} week={week} onClose={onClose} flush />
    </aside>
  );
}

function PlayerSheetBody({
  player,
  leagueId,
  week,
  onClose,
  flush = false,
}: {
  /** Desktop panel: the team card fills the top of the panel, edge to edge. */
  flush?: boolean;
  player: Line;
  leagueId: number;
  week: number;
  onClose?: () => void;
}) {
  const detail = usePlayerProjection(player.player_id, leagueId, week, true);
  const pr = detail.data?.player.projection ?? player.projection;
  const why = pr && detail.data ? explanation(pr.points, detail.data.factors, player.position) : null;
  const usual = detail.data?.factors.find((f) => f.name === "usual");
  const ranked = useRankValues(leagueId).get(player.player_id);
  const season = detail.data?.season;
  // Model 2.x reasons are arrows from his usual (ADR-084); 1.0.0 (kickers, fallback) has factors.
  const reasons: { key: string; up: boolean | null; text: string }[] = why
    ? why.reasons.map((r) => ({ key: r.key, up: r.up, text: r.note || r.label }))
    : (detail.data?.factors ?? []).map((f) => ({
        key: f.name,
        up: f.name === "baseline" || f.effect === 0 ? null : f.effect > 0,
        text: f.note || (FACTOR_LABEL[f.name] ?? f.name),
      }));
  const game =
    player.game_status === "bye"
      ? "Bye"
      : [player.opponent, kickoffLabel(player.kickoff_at)].filter(Boolean).join(", ");
  const diff = pr && usual ? pr.points - usual.value : null;
  // Mid-game the sheet leads with his points so far (owner, 2026-12-20); after the game, his score.
  // The fetched line has the game's state and points even when the screen that opened the sheet
  // (Rankings, Waivers) doesn't carry them; until it loads, the opener's line stands in.
  const fresh = detail.data?.player ?? player;
  const live = fresh.game_status === "in_progress" ? (fresh.live_points ?? null) : null;
  const scored = fresh.actual_points ?? live;

  return (
    <div style={{ "--team": teamChipColor(player.nfl_team) } as React.CSSProperties}>
      <PlayerCard player={player} ranked={ranked} onClose={onClose} flush={flush} />

      {pr && player.game_status !== "bye" ? (
        <>
          <div className="mt-4 flex items-end justify-between gap-3">
            <b
              className={cn(
                "font-display text-[3.2rem] font-black leading-[0.9] tracking-[-0.03em]",
                scored != null && "text-accent",
              )}
            >
              {f1(scored ?? pr.points)}
            </b>
            <span className="pb-0.5 text-right text-[0.86rem] leading-snug text-ink-lo">
              {game && <span className="block font-bold text-ink">{game}</span>}
              {scored != null ? (
                <>
                  {fresh.actual_points != null ? "scored" : "so far"}, projected {f1(pr.points)}
                </>
              ) : diff != null && Math.abs(diff) >= 0.05 ? (
                <>
                  <b className={diff > 0 ? "text-good" : "text-bad"}>
                    {diff > 0 ? "▲" : "▼"} {f1(Math.abs(diff))}
                  </b>{" "}
                  {diff > 0 ? "over" : "under"} his usual
                </>
              ) : (
                "projected"
              )}
            </span>
          </div>
          <SheetRange p10={pr.p10} points={pr.points} p90={pr.p90} actual={scored} />
        </>
      ) : detail.isLoading ? null : (
        <p className="mt-4 text-[0.9rem] text-ink-lo">
          {player.game_status === "bye" ? "On bye this week." : "No projection yet."}
        </p>
      )}

      {detail.isLoading && <p className="mt-4 text-[0.84rem] text-ink-lo">Loading the details…</p>}
      {detail.error && !detail.data && (
        <p className="mt-4 text-[0.84rem] text-ink-lo">Couldn&apos;t load his details.</p>
      )}

      {reasons.length > 0 && (
        <>
          <SheetHeading>Why</SheetHeading>
          <ul>
            {reasons.map((r) => (
              <li
                key={r.key}
                className="flex min-h-[34px] items-center gap-2.5 py-1 text-[0.92rem] font-semibold leading-snug"
              >
                {r.up != null && (
                  <i
                    aria-label={r.up ? "up" : "down"}
                    className={cn(
                      "grid size-[26px] shrink-0 place-items-center rounded-md text-[0.72rem] not-italic",
                      r.up ? "bg-good/15 text-good" : "bg-bad/15 text-bad",
                    )}
                  >
                    {r.up ? "▲" : "▼"}
                  </i>
                )}
                <span className="min-w-0 flex-1">{r.text}</span>
              </li>
            ))}
          </ul>
        </>
      )}

      {season && <SeasonSection season={season} week={week} position={player.position} now={scored} />}
      {season && season.usage.length > 0 && <UsageSection usage={season.usage} />}

      {(player.news || player.practice) && (
        <>
          <SheetHeading>News</SheetHeading>
          <div className="rounded-[10px] bg-overlay/60 p-3 text-[0.92rem] leading-snug">
            {player.practice && (
              <p className="pb-1">
                Last practice: <b>{player.practice}</b>
              </p>
            )}
            {player.news && (
              <>
                {player.news.headline}
                {player.news.story && player.news.story !== player.news.headline && (
                  <p className="mt-1 text-[0.84rem] text-ink-lo">{player.news.story}</p>
                )}
                <small className="mt-1 block text-[0.78rem] text-ink-lo">
                  Rotowire, {timeAgo(player.news.published)}
                </small>
              </>
            )}
          </div>
        </>
      )}

      <details className="mt-4 border-t border-line">
        <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between font-bold">
          What these numbers mean <span aria-hidden>›</span>
        </summary>
        {pr && <p className="mb-2 font-display font-extrabold">{f1(pr.points)} points: what it means</p>}
        <dl className="space-y-2 pb-2 text-[0.86rem]">
          <Meaning term="Projection">Our best guess for his points this week.</Meaning>
          <Meaning term="Range">8 times in 10, he lands in this range.</Meaning>
          <Meaning term="Why">The arrow shows which way each reason moved it from his usual.</Meaning>
          <Meaning term="Season">
            Played weeks show his points, darker for a bigger game. Weeks to come show his projection, tinted Easy, Fair
            or Tough: how many points that defense allows to his position, against the rest of the league.
          </Meaning>
          <Meaning term="Frozen at kickoff">
            Once his game starts, the projection stops changing so you can compare it with what happened.
          </Meaning>
        </dl>
        {pr && <p className="pb-2 text-[0.72rem] text-ink-lo">Model {pr.model_version}</p>}
      </details>
    </div>
  );
}

function SheetHeading({ children, note }: { children: React.ReactNode; note?: string }) {
  return (
    <h3 className="mb-2.5 mt-6 flex items-baseline justify-between font-display text-base font-extrabold">
      {children}
      {note && <span className="font-sans text-[0.8rem] font-semibold text-ink-lo">{note}</span>}
    </h3>
  );
}

/** The top of the sheet in his team's color (ADR-150): his rank large behind his name. */
function PlayerCard({
  player,
  ranked,
  onClose,
  flush = false,
}: {
  flush?: boolean;
  player: Line;
  ranked: Schemas["RankedPlayer"] | undefined;
  onClose?: () => void;
}) {
  const pos = positionLabel(player.position);
  const owner = ranked ? (ranked.is_mine ? "You" : (ranked.team_name ?? "Free agent")) : null;
  return (
    <div
      className={cn("relative overflow-hidden rounded-[10px] p-3.5 text-white", flush && "-mx-4 rounded-b-none p-4")}
      style={{ backgroundColor: teamChipColor(player.nfl_team) }}
    >
      {ranked && (
        <span
          aria-hidden
          className="pointer-events-none absolute -right-1 -top-3.5 font-display text-[5.6rem] font-black leading-none tracking-[-0.05em] text-white/15"
        >
          {pos}
          {ranked.position_rank}
        </span>
      )}
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute right-0 top-0 z-10 grid size-12 place-items-center rounded-full"
        >
          <span className="grid size-[30px] place-items-center rounded-full bg-black/25">
            <X aria-hidden className="size-4" />
          </span>
        </button>
      )}
      <div className={cn("relative flex items-center gap-3", onClose && "pr-10")}>
        <span className="rounded-full bg-raised shadow-[0_0_0_3px_rgba(255,255,255,.9)]">
          <PlayerAvatar
            name={player.name}
            team={player.nfl_team}
            position={player.position}
            imageUrl={player.headshot_url}
            size={58}
          />
        </span>
        <div className="min-w-0">
          <h2 className="font-display text-[1.45rem] font-black leading-[1.05] tracking-[-0.02em]">{player.name}</h2>
          <span className="mt-1 flex items-center gap-1.5 text-[0.86rem] text-white">
            {player.nfl_team && (
              <span
                className="rounded-[3px] bg-white px-1 font-display text-[0.62rem] font-extrabold leading-[15px]"
                style={{ color: teamChipColor(player.nfl_team) }}
              >
                {player.nfl_team}
              </span>
            )}
            {POSITION_NAME[player.position ?? ""] ?? pos}
          </span>
        </div>
      </div>
      {ranked && (
        <dl className="relative mt-3.5 grid grid-cols-3 rounded-md bg-black/20">
          <CardFact term="Rank">
            {pos} {ranked.position_rank}
          </CardFact>
          <CardFact term="Value">{ranked.value ?? "--"}</CardFact>
          <CardFact term="Owner" small>
            {owner}
          </CardFact>
        </dl>
      )}
    </div>
  );
}

const POSITION_NAME: Record<string, string> = {
  QB: "Quarterback",
  RB: "Running back",
  WR: "Wide receiver",
  TE: "Tight end",
  K: "Kicker",
  DEF: "Defense",
};

function CardFact({ term, small, children }: { term: string; small?: boolean; children: React.ReactNode }) {
  return (
    <div className="min-w-0 px-2.5 py-1.5 [&+&]:border-l [&+&]:border-white/20">
      <dt className="text-[0.72rem] font-semibold text-white">{term}</dt>
      <dd className={cn("nums truncate font-extrabold", small ? "pt-0.5 text-[0.95rem]" : "text-[1.2rem]")}>
        {children}
      </dd>
    </div>
  );
}

/**
 * The whole season in 18 squares, 3 rows of 6 (ADR-152): played weeks in his team's color, darker
 * for a bigger game; weeks to come tinted by the matchup with his projection. Then his season in
 * four numbers.
 */
function SeasonSection({
  season,
  week,
  position,
  now,
}: {
  season: Schemas["SeasonOut"];
  /** His points so far this week once his game has started, then his score. */
  now: number | null;
  week: number;
  position: string | null;
}) {
  const grid = seasonGrid(season.games, season.bye_week, week, season.stats_through, season.coming_up, now);
  if (!grid.cells.some((c) => c.kind !== "none")) return null;
  const versus = POSITION_NAME[position ?? ""]?.toLowerCase();
  const label =
    "Season: " +
    grid.cells
      .map((c) => {
        const head = `week ${c.week}${c.opponent ? ` ${c.opponent}` : ""}`;
        if (c.kind === "game") return `${head} scored ${f1(c.points ?? 0)}`;
        if (c.kind === "next")
          return `${head}${c.points != null ? ` projected ${f1(c.points)}` : ""}${c.matchup ? `, ${MATCHUP_WORD[c.matchup]}` : ""}`;
        return `${head} ${c.kind === "bye" ? "bye" : c.kind === "out" ? "did not play" : "no game yet"}`;
      })
      .join("; ");
  return (
    <>
      <SheetHeading note={versus ? `matchups vs ${versus}s` : undefined}>Season</SheetHeading>
      <ol role="img" aria-label={label} className="grid grid-cols-6 gap-[5px]">
        {grid.cells.map((c) => (
          <li
            key={c.week}
            aria-hidden
            className={cn(
              "flex min-h-[64px] flex-col items-center justify-center rounded-md px-0.5 py-1.5 text-center",
              c.kind === "game" && GRID_LEVEL[c.level],
              c.kind === "next" && (c.matchup ? MATCHUP_TILE[c.matchup] : "bg-overlay/60"),
              (c.kind === "bye" || c.kind === "out" || c.kind === "none") &&
                "border-[1.5px] border-dashed border-line text-ink-lo",
              c.current && "outline-2 outline-offset-2 outline-ink",
            )}
          >
            <small className={cn("block text-[0.7rem] leading-tight", c.current ? "font-extrabold" : "font-semibold")}>
              {c.current ? "Now" : `Wk ${c.week}`}
            </small>
            {c.opponent && (
              <span className="block font-display text-[0.7rem] font-extrabold leading-tight">{c.opponent}</span>
            )}
            <b className="nums block text-[0.92rem] font-extrabold leading-tight">
              {c.kind === "game" || c.kind === "next"
                ? c.points != null
                  ? f1(c.points)
                  : "--"
                : c.kind === "bye"
                  ? "Bye"
                  : c.kind === "out"
                    ? "Out"
                    : "--"}
            </b>
            {c.kind === "next" && c.matchup && (
              <span className="block font-display text-[0.62rem] font-extrabold leading-tight text-[var(--m)]">
                {MATCHUP_WORD[c.matchup]}
              </span>
            )}
          </li>
        ))}
      </ol>
      <dl className="mt-3 grid grid-cols-4 rounded-[10px] border border-line text-center">
        <TotalFact term="Games">{grid.totals.games}</TotalFact>
        <TotalFact term="Points">{f1(grid.totals.points)}</TotalFact>
        <TotalFact term="A game">{f1(grid.totals.perGame)}</TotalFact>
        <TotalFact term={`${positionLabel(position)} rank`}>{season.rank ?? "--"}</TotalFact>
      </dl>
    </>
  );
}

// Team blue in four steps: the three light steps keep the page's text color, the full one white
// (it is the team chip color, 4.5:1 or better with white, ADR-113).
const GRID_LEVEL = [
  "bg-[color-mix(in_srgb,var(--team)_14%,var(--raised))] text-ink",
  "bg-[color-mix(in_srgb,var(--team)_28%,var(--raised))] text-ink",
  "bg-[color-mix(in_srgb,var(--team)_46%,var(--raised))] text-ink",
  "bg-[var(--team)] text-white",
];

function TotalFact({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="py-2 [&+&]:border-l [&+&]:border-line">
      <dt className="text-[0.72rem] font-semibold text-ink-lo">{term}</dt>
      <dd className="nums text-[1.1rem] font-extrabold">{children}</dd>
    </div>
  );
}

const MATCHUP_TILE = {
  easy: "bg-good/12 shadow-[inset_0_-4px_0_var(--good)] [--m:var(--good)]",
  fair: "bg-warn/12 shadow-[inset_0_-4px_0_var(--warn)] [--m:var(--warn)]",
  tough: "bg-bad/12 shadow-[inset_0_-4px_0_var(--bad)] [--m:var(--bad)]",
} as const;

function UsageSection({ usage }: { usage: readonly Schemas["UsageStat"][] }) {
  return (
    <>
      <SheetHeading note="last 3 games">How much he plays</SheetHeading>
      <dl className="grid grid-cols-2 gap-2">
        {usageTiles(usage).map((t) => (
          <div key={t.key} className="rounded-lg bg-overlay/60 p-2.5">
            <dt className="text-[0.76rem] font-semibold text-ink-lo">{t.label}</dt>
            <dd>
              <b className="nums text-[1.3rem] font-extrabold">{t.value}</b>
              {t.change !== 0 && (
                <span className={cn("nums ml-1 text-[0.8rem] font-extrabold", t.change > 0 ? "text-good" : "text-bad")}>
                  {t.change > 0 ? "▲" : "▼"} {t.changeText}
                  <span className="sr-only"> from his season</span>
                </span>
              )}
              <span aria-hidden className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-overlay">
                <i className="block h-full rounded-full bg-[var(--team)]" style={{ width: `${t.fill * 100}%` }} />
              </span>
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

function Meaning({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="font-bold">{term}</dt>
      <dd className="text-ink-lo">{children}</dd>
    </div>
  );
}

/** One Volt band from bust to boom with a tick at the projection (DESIGN.md: Volt in the sheet). */
function SheetRange({ p10, points, p90, actual }: { p10: number; points: number; p90: number; actual: number | null }) {
  const lo = Math.min(0, p10, actual ?? 0);
  const hi = Math.max(p90, points, actual ?? 0) * 1.1 || 1;
  const at = (x: number) => ((x - lo) / (hi - lo)) * 100;
  return (
    <div>
      <div
        role="img"
        aria-label={`Range ${f1(p10)} to ${f1(p90)}, projection ${f1(points)}${actual != null ? `, scored ${f1(actual)}` : ""}`}
        className="relative mb-0.5 mt-2 h-[30px]"
      >
        <div className="absolute inset-x-0 top-[11px] h-2 rounded bg-overlay shadow-[inset_0_0_0_1px_var(--line)]" />
        <div
          className="absolute top-[11px] h-2 rounded bg-brand shadow-[inset_0_0_0_1.5px_var(--accent)]"
          style={{ left: `${at(p10)}%`, width: `${at(p90) - at(p10)}%` }}
        />
        <div
          className="absolute top-[5px] h-5 w-[3px] -translate-x-1/2 rounded-sm bg-ink"
          style={{ left: `${at(points)}%` }}
        />
        {actual != null && (
          <div
            className="absolute top-[9px] size-3 -translate-x-1/2 rounded-full border-2 border-raised bg-ink"
            style={{ left: `${at(actual)}%` }}
          />
        )}
      </div>
      <div className="nums flex justify-between text-[0.78rem] text-ink-lo">
        <span>
          Bad day <b className="font-extrabold text-ink">{f1(p10)}</b>
        </span>
        <span>
          Big day <b className="font-extrabold text-ink">{f1(p90)}</b>
        </span>
      </div>
    </div>
  );
}
