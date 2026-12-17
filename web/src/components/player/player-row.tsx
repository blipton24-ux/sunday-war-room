"use client";

import { useState } from "react";

import { Chip } from "@/components/ui/primitives";
import type { Schemas } from "@/lib/api/client";
import { usePlayerProjection } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, signed } from "@/lib/format";
import { explanation, headlinePoints, injuryLabel, rangeStyle, vibe } from "@/lib/insights";
import { positionLabel, positionText } from "@/lib/positions";
import { teamChipColor } from "@/lib/teams";

import { PlayerAvatar } from "./avatar";
import { RangeBar } from "./range-bar";

type Line = Schemas["PlayerLine"];

const FACTOR_LABEL: Record<string, string> = {
  baseline: "Recent form",
  opponent: "Opponent",
  role: "Role",
  depth: "Depth chart",
  injury: "Injury",
  bye: "Bye",
};

function factorValue(f: Schemas["Factor"]): string {
  return f.name === "baseline" ? f1(f.value) : `×${f.value.toFixed(2)}`;
}

/** A tappable player row; expanding it shows the range, the reasons, and recent games. */
export function PlayerRow({
  player,
  leagueId,
  week,
  dim,
  recommended,
  index = 0,
}: {
  player: Line;
  leagueId: number;
  week: number;
  dim?: boolean;
  recommended?: boolean;
  index?: number;
}) {
  const [open, setOpen] = useState(false);
  const detail = usePlayerProjection(player.player_id, leagueId, week, open);
  const head = headlinePoints(player);
  const v = vibe(player);
  const pr = player.projection;
  const injury = injuryLabel(player.injury_status, pr?.p_play);
  const [story, setStory] = useState(false);
  const shown = detail.data?.player.projection;
  const why = shown && detail.data ? explanation(shown.points, detail.data.factors, player.position) : null;

  return (
    <div
      className={cn(
        "animate-fade-up relative overflow-hidden rounded-[10px] bg-raised transition-colors hover:bg-overlay",
        open && "bg-overlay",
        dim && !open && "opacity-75",
      )}
      style={{ animationDelay: `${Math.min(index, 12) * 35}ms` }}
    >
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex min-h-16 w-full items-center gap-3 py-2.5 pl-2.5 pr-3.5 text-left"
      >
        <PlayerAvatar
          name={player.name}
          team={player.nfl_team}
          position={player.position}
          imageUrl={player.headshot_url}
          slot={player.slot}
        />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[0.95rem] font-semibold">{player.name}</span>
          <span className="mt-1 flex items-center gap-1.5 text-[0.72rem]">
            <b className={positionText(player.position)}>{positionLabel(player.position)}</b>
            {player.nfl_team && <TeamChip team={player.nfl_team} />}
            <span className="truncate text-ink-lo">
              {player.opponent ?? "BYE"}
              {player.game_detail && player.game_status === "in_progress" && <> · {player.game_detail}</>}
            </span>
            {player.has_ball && (
              <span className="size-1.5 shrink-0 rounded-full bg-brand" title="His team has the ball" aria-label="has the ball" />
            )}
            {injury && <Tag tone="warn">{injury}</Tag>}
            {player.news?.this_week && (
              <span className="size-1.5 shrink-0 rounded-full bg-sea" title="News this week" aria-label="news this week" />
            )}
            {player.game_status === "bye" && <Tag tone="neutral">BYE</Tag>}
            {recommended && <Tag tone="good">Start</Tag>}
          </span>
        </span>
        <span className="flex shrink-0 flex-col items-end">
          <span className="flex items-center gap-1.5">
            {v === "boom" && <Tag tone="good">🔥 Boom</Tag>}
            {player.game_status === "in_progress" && <Chip tone="live">Live</Chip>}
            <span className="stat text-[1.4rem]">{head.main}</span>
          </span>
          <small className="nums mt-1 text-[0.68rem] text-ink-faint">{head.sub}</small>
        </span>
      </button>

      {open && (
        <div className="px-3 pb-3.5">
          <div className="flex items-center gap-1.5 border-t border-line pt-3">
            <span className="text-xs font-semibold text-ink-mid">This week</span>
            {player.game_status === "bye" ? (
              <Tag tone="neutral">On bye</Tag>
            ) : v === "boom" ? (
              <Tag tone="good">🔥 Boom</Tag>
            ) : v === "bust" ? (
              <Tag tone="bad">Bust</Tag>
            ) : pr ? (
              <Tag tone="neutral">{rangeStyle(pr) === "volatile" ? "🎢 Boom or bust" : "🧱 Steady"}</Tag>
            ) : null}
          </div>

          {(player.news || player.practice) && (
            <div className="mt-3 rounded-md bg-high px-3 py-2 text-[0.75rem]">
              {player.practice && (
                <p className="text-ink-lo">
                  Last practice: <b className="text-ink-mid">{player.practice}</b>
                </p>
              )}
              {player.news && (
                <div className={cn(player.practice && "mt-1.5")}>
                  <p className="text-ink">
                    <span className="mr-1.5 text-[0.68rem] font-semibold text-sea">
                      {player.news.this_week ? "News" : "Injury news"} · {newsDate(player.news.published)}
                    </span>
                    {player.news.headline}
                  </p>
                  {player.news.story && player.news.story !== player.news.headline && (
                    <>
                      {story && <p className="mt-1 text-ink-lo">{player.news.story}</p>}
                      <button
                        type="button"
                        onClick={() => setStory((s) => !s)}
                        className="mt-1 text-[0.7rem] font-semibold text-sea underline"
                      >
                        {story ? "Less" : "Read more"}
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {pr && player.game_status !== "bye" && (
            <div className="mt-1.5">
              <RangeBar p10={pr.p10} points={pr.points} p90={pr.p90} actual={player.actual_points} />
            </div>
          )}

          {detail.isLoading && <p className="mt-3 text-xs text-ink-lo">Loading the details…</p>}
          {detail.data && (
            <>
              {why && (
                <div className="mt-3">
                  <p className="mb-1.5 text-[0.7rem] font-semibold text-sea">Why this number</p>
                  <p className="nums text-sm font-semibold text-ink">{why.headline}</p>
                  <ul className="mt-1.5 space-y-1 text-[0.72rem] text-ink-lo">
                    {why.reasons.map((r) => (
                      <li key={r.key}>
                        <span className={cn("nums mr-1.5 inline-block w-5 font-bold", r.up ? "text-good" : "text-bad")}>
                          {r.arrow}
                        </span>
                        <span className="font-semibold text-ink-mid">{r.label}:</span> {r.note}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {!why && detail.data.factors.length > 0 && (
                <div className="mt-3">
                  <p className="mb-1.5 text-[0.7rem] font-semibold text-sea">Why this number</p>
                  <div className="flex flex-wrap gap-1.5">
                    {detail.data.factors.map((f) => (
                      <span
                        key={f.name}
                        title={f.note}
                        className="rounded-full bg-high px-2.5 py-1 text-[0.7rem] font-semibold text-ink-mid"
                      >
                        {FACTOR_LABEL[f.name] ?? f.name} <b className="nums text-ink">{factorValue(f)}</b>
                        {f.name !== "baseline" && f.effect !== 0 && (
                          <span className={cn("nums ml-1", f.effect > 0 ? "text-good" : "text-bad")}>
                            {signed(f.effect)}
                          </span>
                        )}
                      </span>
                    ))}
                  </div>
                  <ul className="mt-2 space-y-1 text-[0.72rem] text-ink-lo">
                    {detail.data.factors.map((f) => (
                      <li key={f.name}>{f.note}</li>
                    ))}
                  </ul>
                </div>
              )}
              {detail.data.recent_games.length > 0 && (
                <div className="mt-3">
                  <p className="mb-1.5 text-[0.7rem] font-semibold text-sea">Recent games</p>
                  <div className="flex gap-1.5">
                    {detail.data.recent_games.map((g) => (
                      <span key={g.week} className="rounded-md bg-high px-2.5 py-1.5 text-center">
                        <span className="stat block text-sm">{f1(g.points)}</span>
                        <span className="text-[0.62rem] text-ink-lo">
                          Wk {g.week} {g.opponent ?? ""}
                        </span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
          {pr && (
            <p className="mt-3 inline-flex items-center gap-1.5 text-[0.72rem] text-ink-lo">
              <i className={cn("size-2 rounded-full", pr.frozen ? "bg-sea" : "bg-good")} />
              {pr.frozen ? "Frozen at kickoff" : "Updates until kickoff"} · model {pr.model_version}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function Tag({ tone, children }: { tone: "warn" | "neutral" | "good" | "bad"; children: React.ReactNode }) {
  const cls = {
    warn: "border-current text-warn",
    neutral: "border-line text-ink-lo",
    good: "border-current text-good",
    bad: "border-current text-bad",
  }[tone];
  return (
    <span className={cn("rounded-sm border-[1.5px] px-1 text-[0.62rem] font-bold leading-[14px]", cls)}>
      {children}
    </span>
  );
}

/** The NFL team's code on its color (ADR-113): no league logos, readable at 0.62rem. */
function TeamChip({ team }: { team: string }) {
  return (
    <span
      className="shrink-0 rounded-[3px] px-1 font-display text-[0.62rem] font-extrabold leading-[15px] text-white"
      style={{ backgroundColor: teamChipColor(team) }}
    >
      {team}
    </span>
  );
}

/** "Nov 30" for a news note's date. */
function newsDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}
