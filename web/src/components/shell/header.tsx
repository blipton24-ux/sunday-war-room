"use client";

import { useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { useLeague } from "@/components/league-context";
import { useMatchupFocus } from "@/components/matchup-focus";
import { useToast } from "@/components/ui/toast";
import type { Schemas } from "@/lib/api/client";
import { isApiError } from "@/lib/api/client";
import {
  isFinished,
  useJob,
  useMatchup,
  useRefreshLeague,
} from "@/lib/api/queries";
import { f1, pct } from "@/lib/format";
import { boardScores, gameState } from "@/lib/matchup";

import { GrownLayer } from "./grown-strip";
import { Logo } from "./logo";
import { StateTag } from "./state-tag";

/**
 * The score strip on top of every screen (ADR-112): logo, your score and your opponent's, a
 * LIVE / FINAL / PROJ tag, the win chance and a thin Volt win bar. Before games start it shows
 * projected totals. On a phone it sits under the status bar; on desktop it spans the top of the
 * main area, next to the sidebar. Tapping the scores opens Matchup (ADR-130); on Matchup it is
 * the grown scoreboard first and collapses into this slim strip as you scroll (ADR-129).
 */
export function ScoreStrip() {
  const { league, leagueId, week } = useLeague();
  const onMatchup = usePathname() === "/matchup";
  const { teamId } = useMatchupFocus();
  const matchup = useMatchup(leagueId, week, onMatchup ? teamId : null);
  const m = matchup.data;
  const hasRoster = (m?.me.starters.length ?? 0) > 0;
  const grown = onMatchup && hasRoster && m?.opponent != null;
  const header = useRef<HTMLElement>(null);
  const slim = useRef<HTMLDivElement>(null);
  const [space, setSpace] = useState(0);
  // The slim strip's height as --header-h, so a screen can pin its own controls under it
  // (Rankings, ADR-151).
  useEffect(() => {
    const el = slim.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const set = () => {
      const pad = header.current ? parseFloat(getComputedStyle(header.current).paddingTop) || 0 : 0;
      // + 1 for the strip's bottom border.
      document.documentElement.style.setProperty("--header-h", `${Math.round(el.offsetHeight + pad + 1)}px`);
    };
    const ro = new ResizeObserver(set);
    ro.observe(el);
    set();
    return () => ro.disconnect();
  }, []);
  return (
    <>
      <header
        ref={header}
        className="sticky top-0 z-40 border-b border-line bg-raised pt-[env(safe-area-inset-top)]"
      >
        <div ref={slim} className="relative z-10">
          <div className="mx-auto flex h-14 max-w-[1600px] items-center gap-3.5 px-4 lg:px-8">
            <Link
              href="/"
              aria-label="No Huddle, home"
              className="grid size-11 shrink-0 place-items-center lg:hidden"
            >
              <Logo size={28} />
            </Link>
            {/* A week with no roster yet (a future week) is not a bye: show nothing (QA ISSUE-001). */}
            {hasRoster ? (
              <Scores m={m!} me={league?.my_team_id} onMatchup={onMatchup} />
            ) : (
              <span className="h-8 flex-1" aria-hidden />
            )}
          </div>
          {hasRoster && m?.outlook && (
            <WinBar
              chance={m.outlook.win_probability}
              label={`${pct(m.outlook.win_probability)} chance to win`}
            />
          )}
        </div>
        {grown && (
          <GrownLayer
            m={m!}
            userTeamId={league?.my_team_id}
            headerRef={header}
            slimRef={slim}
            onSpace={setSpace}
          />
        )}
      </header>
      {grown && <div aria-hidden style={{ height: space }} />}
    </>
  );
}

/** The scores in the slim strip: one tap target that opens Matchup, or on Matchup scrolls up. */
function Scores({
  m,
  me,
  onMatchup,
}: {
  m: Schemas["MatchupOut"];
  me: number | null | undefined;
  onMatchup: boolean;
}) {
  const state = gameState(m);
  const { mine, theirs, projected } = boardScores(m);
  const myLabel = m.me.team_id === me ? "You" : m.me.name;
  const theirLabel = m.opponent ? (m.opponent.team_id === me ? "You" : m.opponent.name) : null;
  const chance = m.outlook?.win_probability;
  // Spoken: "Matchup: You 84.2 Riverside 71.0 LIVE 61% to win". Only extra words are hidden ones,
  // so the link's name always contains the text on screen (WCAG label in name).
  const body = (
    <>
      <span className="sr-only">Matchup: </span>
      <Side label={myLabel} value={mine} />
      {m.opponent ? (
        <Side label={theirLabel!} value={theirs} />
      ) : (
        <span className="text-sm text-ink-lo">Bye week</span>
      )}
      <span className="ml-auto flex shrink-0 items-center gap-2 text-[0.78rem] text-ink-lo">
        <StateTag state={state} projected={projected} />
        {chance != null && (
          <>
            <b className="stat text-base text-ink">{pct(chance)}</b>
            <span className="sr-only sm:not-sr-only">to win</span>
          </>
        )}
      </span>
    </>
  );
  const cls = "flex h-14 min-w-0 flex-1 items-center gap-3.5 text-left";
  return onMatchup ? (
    <button
      type="button"
      onClick={() => window.scrollTo({ top: 0, behavior: reducedMotion() ? "auto" : "smooth" })}
      className={cls}
    >
      {body}
      <span className="sr-only">. Back to the top</span>
    </button>
  ) : (
    <Link href="/matchup" className={cls}>
      {body}
    </Link>
  );
}

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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

function WinBar({ chance, label }: { chance: number; label: string }) {
  return (
    <div className="mx-auto max-w-[1600px] px-4 pb-2 lg:px-8">
      <div
        role="img"
        aria-label={label}
        className="h-[5px] overflow-hidden rounded-full bg-overlay"
      >
        <div
          className="h-full bg-brand shadow-[inset_0_0_0_1px_var(--accent)]"
          style={{ width: `${Math.round(chance * 100)}%` }}
        />
      </div>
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
