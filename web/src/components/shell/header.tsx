"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { useLeague } from "@/components/league-context";
import { gameState } from "@/components/matchup";
import { useToast } from "@/components/ui/toast";
import type { Schemas } from "@/lib/api/client";
import { isApiError } from "@/lib/api/client";
import {
  isFinished,
  useJob,
  useMatchup,
  useRefreshLeague,
} from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, pct } from "@/lib/format";

import { Logo } from "./logo";

/**
 * The score strip on top of every screen (ADR-112): logo, your score and your opponent's, a
 * LIVE / FINAL / PROJ tag, the win chance and a thin Volt win bar. Before games start it shows
 * projected totals. On a phone it sits under the status bar; on desktop it spans the top of the
 * main area, next to the sidebar.
 */
export function ScoreStrip() {
  const { leagueId, week } = useLeague();
  const matchup = useMatchup(leagueId, week);
  const hasRoster = (matchup.data?.me.starters.length ?? 0) > 0;
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-raised pt-[env(safe-area-inset-top)]">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center gap-3.5 px-4 lg:px-8">
        <Link
          href="/"
          aria-label="No Huddle, home"
          className="grid size-11 shrink-0 place-items-center lg:hidden"
        >
          <Logo size={28} />
        </Link>
        {/* A week with no roster yet (a future week) is not a bye: show nothing (QA ISSUE-001). */}
        {hasRoster ? <Scores m={matchup.data!} /> : <span className="h-8 flex-1" aria-hidden />}
      </div>
      {hasRoster && matchup.data?.outlook && (
        <WinBar
          chance={matchup.data.outlook.win_probability}
          label={`${pct(matchup.data.outlook.win_probability)} chance to win`}
        />
      )}
    </header>
  );
}

function Scores({ m }: { m: Schemas["MatchupOut"] }) {
  const state = gameState(m);
  const scored =
    state != null || (m.me.score ?? 0) > 0 || (m.opponent?.score ?? 0) > 0;
  const mine = scored ? m.me.score : m.me.projected_total;
  const theirs = scored ? m.opponent?.score : m.opponent?.projected_total;
  return (
    <div className="flex min-w-0 flex-1 items-center gap-3.5">
      <Side label="You" value={mine} />
      {m.opponent ? (
        <Side label={m.opponent.name} value={theirs} />
      ) : (
        <span className="text-sm text-ink-lo">Bye week</span>
      )}
      <span className="ml-auto flex shrink-0 items-center gap-2 text-[0.78rem] text-ink-lo">
        <StateTag state={state} projected={!scored} />
        {m.outlook && (
          <>
            <b className="stat text-base text-ink">
              {pct(m.outlook.win_probability)}
            </b>
            <span className="hidden sm:inline">to win</span>
          </>
        )}
      </span>
    </div>
  );
}

function Side({
  label,
  value,
}: {
  label: string;
  value: number | null | undefined;
}) {
  return (
    <div className="flex min-w-0 flex-col leading-tight">
      <small className="max-w-28 truncate text-[0.7rem] text-ink-lo sm:max-w-48">
        {label}
      </small>
      <span className="stat text-[1.2rem]">{f1(value)}</span>
    </div>
  );
}

/** LIVE and FINAL from the games; PROJ before anything has been scored. Words, never color alone. */
function StateTag({
  state,
  projected,
}: {
  state: "live" | "final" | null;
  projected: boolean;
}) {
  if (state === "live")
    return (
      <span className="rounded-sm bg-brand px-1.5 py-px font-display text-[0.62rem] font-extrabold text-on-brand">
        LIVE
      </span>
    );
  const word = state === "final" ? "FINAL" : projected ? "PROJ" : null;
  if (!word) return null;
  return (
    <span className="rounded-sm border-[1.5px] border-current px-1 font-display text-[0.58rem] font-extrabold">
      {word}
    </span>
  );
}

function WinBar({ chance, label }: { chance: number; label: string }) {
  return (
    <div className="mx-auto max-w-[1600px] px-4 pb-2 lg:px-8">
      <div
        role="img"
        aria-label={label}
        className="h-[5px] overflow-hidden rounded-full bg-overlay"
      >
        <div
          className="h-full bg-brand"
          style={{ width: `${Math.round(chance * 100)}%` }}
        />
      </div>
    </div>
  );
}

/**
 * Previous / this week / next week, beside each page title (ADR-112). Each arrow is a 44 px
 * touch target; tapping the week returns to the league's current week.
 */
export function WeekStepper() {
  const { week, setWeek, league } = useLeague();
  if (week == null) return null;
  const current = league?.current_week;
  const step =
    "grid size-11 shrink-0 place-items-center text-ink-lo hover:text-ink disabled:opacity-30";
  return (
    <div className="flex shrink-0 items-center">
      <button
        aria-label="Previous week"
        disabled={week <= 1}
        onClick={() => setWeek(week - 1)}
        className={step}
      >
        <ChevronLeft className="size-[18px]" />
      </button>
      <button
        onClick={() => current && setWeek(current)}
        title={
          current && week !== current ? `Back to week ${current}` : undefined
        }
        className={cn(
          "nums min-h-11 font-display text-[0.95rem] font-extrabold",
          current &&
            week !== current &&
            "text-accent underline underline-offset-4",
        )}
      >
        Week {week}
      </button>
      <button
        aria-label="Next week"
        disabled={week >= 18}
        onClick={() => setWeek(week + 1)}
        className={step}
      >
        <ChevronRight className="size-[18px]" />
      </button>
    </div>
  );
}

/** Starts a league sync and reports how it went; used by the More menu and the sidebar. */
export function useRefreshAction(): { refresh: () => void; busy: boolean } {
  const { leagueId } = useLeague();
  const mutation = useRefreshLeague();
  const [jobId, setJobId] = useState<string | null>(null);
  const job = useJob(jobId);
  const qc = useQueryClient();
  const toast = useToast();

  useEffect(() => {
    if (!jobId || !isFinished(job.data)) return;
    toast(
      job.data?.status === "done"
        ? "League updated"
        : "Sync failed. Try again in a minute.",
    );
    if (job.data?.status === "done") void qc.invalidateQueries();
    setJobId(null);
  }, [job.data, jobId, qc, toast]);

  return {
    busy: mutation.isPending || jobId != null,
    refresh: () => {
      if (leagueId == null) return;
      mutation.mutate(leagueId, {
        onSuccess: (r) => {
          setJobId(r.job_id);
          toast("Syncing in the background…");
          void qc.invalidateQueries({ queryKey: ["leagues"] });
        },
        onError: (e) =>
          toast(isApiError(e) ? e.message : "Couldn't start a sync"),
      });
    },
  };
}
