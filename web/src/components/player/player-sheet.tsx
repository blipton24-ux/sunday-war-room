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
import { lastGames } from "@/lib/last-games";
import { positionLabel } from "@/lib/positions";

import { PlayerAvatar } from "./avatar";
import { TeamChip } from "./player-row";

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
  return useSyncExternalStore(subscribeDesktop, () => desktop().matches, () => false);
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
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute right-2 top-2 z-20 grid size-12 place-items-center rounded-full text-ink-lo"
        >
          <span className="grid size-[30px] place-items-center rounded-full bg-overlay">
            <X aria-hidden className="size-4" />
          </span>
        </button>
        <PlayerSheetBody player={player} leagueId={leagueId} week={week} />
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
      className="scrollbar-none relative h-full overflow-y-auto overscroll-contain rounded-[10px] bg-raised p-4 shadow-card"
    >
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute right-1 top-1 grid size-11 place-items-center rounded-full text-ink-lo"
        >
          <span className="grid size-[30px] place-items-center rounded-full bg-overlay">
            <X aria-hidden className="size-4" />
          </span>
        </button>
      )}
      <PlayerSheetBody player={player} leagueId={leagueId} week={week} />
    </aside>
  );
}

function PlayerSheetBody({ player, leagueId, week }: { player: Line; leagueId: number; week: number }) {
  const detail = usePlayerProjection(player.player_id, leagueId, week, true);
  const pr = detail.data?.player.projection ?? player.projection;
  const why = pr && detail.data ? explanation(pr.points, detail.data.factors, player.position) : null;
  const usual = detail.data?.factors.find((f) => f.name === "usual");
  const ranked = useRankValues(leagueId).get(player.player_id);
  // Model 2.x reasons are arrows from his usual (ADR-084); 1.0.0 (kickers, fallback) has factors.
  const reasons: { key: string; up: boolean | null; label: string; note: string }[] = why
    ? why.reasons
    : (detail.data?.factors ?? []).map((f) => ({
        key: f.name,
        up: f.name === "baseline" || f.effect === 0 ? null : f.effect > 0,
        label: FACTOR_LABEL[f.name] ?? f.name,
        note: f.note,
      }));
  const game = player.game_status === "bye" ? "Bye" : [player.opponent, kickoffLabel(player.kickoff_at)].filter(Boolean).join(", ");

  return (
    <div>
      <div className="flex items-center gap-3 pr-10">
        <PlayerAvatar name={player.name} team={player.nfl_team} position={player.position} imageUrl={player.headshot_url} size={52} />
        <div className="min-w-0">
          <h2 className="truncate font-display text-[1.3rem] font-extrabold tracking-[-0.01em]">{player.name}</h2>
          <span className="mt-0.5 flex items-center gap-1.5 text-[0.84rem] text-ink-lo">
            {player.nfl_team && <TeamChip team={player.nfl_team} />}
            {positionLabel(player.position)}
            {game ? `, ${game}` : ""}
          </span>
        </div>
      </div>
      {ranked && <RankStrip ranked={ranked} />}

      {pr && player.game_status !== "bye" ? (
        <>
          <div className="mb-1 mt-4 flex items-baseline gap-2.5">
            <b className={cn("font-display text-[2rem] font-black tracking-[-0.02em]", player.actual_points != null && "text-accent")}>
              {f1(player.actual_points ?? pr.points)}
            </b>
            <span className="text-[0.86rem] text-ink-lo">
              {player.actual_points != null
                ? `points scored, projected ${f1(pr.points)}`
                : `points projected${usual ? `, his usual is ${f1(usual.value)}` : ""}`}
            </span>
          </div>
          <SheetRange p10={pr.p10} points={pr.points} p90={pr.p90} actual={player.actual_points} />
          <p className="mt-1 text-[0.8rem] text-ink-lo">8 times in 10, he lands in this range.</p>
        </>
      ) : detail.isLoading ? null : (
        <p className="mt-4 text-[0.9rem] text-ink-lo">{player.game_status === "bye" ? "On bye this week." : "No projection yet."}</p>
      )}

      {detail.isLoading && <p className="mt-4 text-[0.84rem] text-ink-lo">Loading the details…</p>}
      {detail.error && !detail.data && <p className="mt-4 text-[0.84rem] text-ink-lo">Couldn&apos;t load his details.</p>}

      {reasons.length > 0 && (
        <>
          <h3 className="mb-1.5 mt-[18px] font-display text-[0.95rem] font-extrabold">Why {f1(pr!.points)}</h3>
          {reasons.map((r, i) => (
            <div key={r.key} className={cn("flex gap-2.5 py-2 text-[0.9rem] leading-snug", i > 0 && "border-t border-line")}>
              {r.up == null ? null : (
                <i className={cn("w-3.5 shrink-0 font-extrabold not-italic", r.up ? "text-good" : "text-bad")} aria-label={r.up ? "up" : "down"}>
                  {r.up ? "▲" : "▼"}
                </i>
              )}
              <div>
                {r.label}
                <small className="block text-[0.8rem] text-ink-lo">{r.note}</small>
              </div>
            </div>
          ))}
        </>
      )}

      {detail.data && detail.data.recent_games.length > 0 && (
        <LastFive games={detail.data.recent_games} />
      )}

      {(player.news || player.practice) && (
        <>
          <h3 className="mb-1.5 mt-[18px] font-display text-[0.95rem] font-extrabold">News</h3>
          {player.practice && (
            <p className="py-1 text-[0.9rem]">
              Last practice: <b>{player.practice}</b>
            </p>
          )}
          {player.news && (
            <div className="py-1 text-[0.9rem] leading-snug">
              {player.news.headline}
              {player.news.story && player.news.story !== player.news.headline && (
                <p className="mt-1 text-[0.84rem] text-ink-lo">{player.news.story}</p>
              )}
              <small className="block text-[0.8rem] text-ink-lo">Rotowire, {timeAgo(player.news.published)}</small>
            </div>
          )}
        </>
      )}

      <details className="mt-3 border-t border-line">
        <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between font-bold">
          What these numbers mean <span aria-hidden>›</span>
        </summary>
        {pr && <p className="mb-2 font-display font-extrabold">{f1(pr.points)} points: what it means</p>}
        <dl className="space-y-2 pb-2 text-[0.86rem]">
          <Meaning term="Projection">Our best guess for his points this week.</Meaning>
          <Meaning term="Range">8 times in 10, he lands in this range.</Meaning>
          <Meaning term="Why">The arrows show what moved it from his usual.</Meaning>
          <Meaning term="Frozen at kickoff">
            Once his game starts, the projection stops changing so you can compare it with what happened.
          </Meaning>
        </dl>
        {pr && <p className="pb-2 text-[0.72rem] text-ink-lo">Model {pr.model_version}</p>}
      </details>
    </div>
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
        <div className="absolute top-[5px] h-5 w-[3px] -translate-x-1/2 rounded-sm bg-ink" style={{ left: `${at(points)}%` }} />
        {actual != null && (
          <div
            className="absolute top-[9px] size-3 -translate-x-1/2 rounded-full border-2 border-raised bg-ink"
            style={{ left: `${at(actual)}%` }}
          />
        )}
      </div>
      <div className="nums flex justify-between text-[0.78rem] text-ink-lo">
        <span>
          Bust <b className="font-bold text-ink">{f1(p10)}</b>
        </span>
        <span>
          Proj <b className="font-bold text-ink">{f1(points)}</b>
        </span>
        <span>
          Boom <b className="font-bold text-ink">{f1(p90)}</b>
        </span>
      </div>
    </div>
  );
}

/** Position rank and 0-100 value over the rest of the season, as labelled numbers (ADR-145). */
function RankStrip({ ranked }: { ranked: Schemas["RankedPlayer"] }) {
  const pos = positionLabel(ranked.player.position);
  return (
    <dl className="mt-3 grid grid-cols-2 rounded-[10px] bg-overlay px-3 py-2">
      <div>
        <dt className="text-[0.72rem] font-bold text-ink-lo">Rank</dt>
        <dd className="nums font-display text-base font-extrabold">
          {pos}
          {ranked.position_rank}
        </dd>
      </div>
      {ranked.value != null && (
        <div className="border-l-[1.5px] border-line pl-3">
          <dt className="text-[0.72rem] font-bold text-ink-lo">Value</dt>
          <dd className="nums font-display text-base font-extrabold">{ranked.value}</dd>
        </div>
      )}
    </dl>
  );
}

/** Last 5 games (ADR-128): muted bars, the value on each, his average dashed (ADR-145). */
function LastFive({ games }: { games: readonly Schemas["GameLine"][] }) {
  const g = lastGames(games);
  const PLOT = 78; // px for the tallest bar, leaving room for its value above
  const label =
    "Last games: " +
    g.games.map((x) => `Week ${x.week} ${x.opponent ?? ""} ${f1(x.points)} points`).join("; ") +
    `. Average ${f1(g.average)}.`;
  return (
    <>
      <h3 className="mb-1.5 mt-[18px] flex items-baseline justify-between font-display text-[0.95rem] font-extrabold">
        Last {g.games.length} games
        <span className="font-sans text-[0.8rem] font-semibold text-ink-lo">{g.note}</span>
      </h3>
      <div role="img" aria-label={label}>
        <div className="relative flex h-[118px] items-end gap-2 border-b border-line pt-[18px]" aria-hidden>
          {g.games.map((x) => (
            <div key={x.week} className="flex h-full flex-1 flex-col items-center justify-end" title={`Wk ${x.week} ${x.opponent ?? ""}: ${f1(x.points)} pts`}>
              <b className="nums relative z-10 mb-[3px] rounded-sm bg-raised px-0.5 text-[0.84rem] font-bold">{f1(x.points)}</b>
              <i className="block w-full max-w-10 rounded-t bg-ink-lo opacity-80" style={{ height: Math.max(2, x.height * PLOT) }} />
            </div>
          ))}
          <div className="pointer-events-none absolute inset-x-0 border-t-2 border-dashed border-ink" style={{ bottom: g.averageHeight * PLOT }} />
        </div>
        <div className="mt-1 flex gap-2" aria-hidden>
          {g.games.map((x) => (
            <span key={x.week} className="flex-1 text-center text-[0.72rem] leading-tight text-ink-lo">
              Wk {x.week}
              <br />
              {x.opponent}
            </span>
          ))}
        </div>
        <p className="mt-1.5 flex items-center gap-1.5 text-[0.72rem] font-bold" aria-hidden>
          <i className="inline-block w-4 border-t-2 border-dashed border-ink" />
          average {f1(g.average)}
        </p>
      </div>
    </>
  );
}
