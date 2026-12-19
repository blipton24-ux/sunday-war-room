"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";

import { useLeague } from "@/components/league-context";
import { CallCard, QuestionableAdvice, ResultRow, SetRow, UnscoredLine } from "@/components/lineup-call";
import { PlayerRow } from "@/components/player/player-row";
import { PlayerPanel, PlayerSheet, useIsDesktop } from "@/components/player/player-sheet";
import { Gate, TitleRow } from "@/components/screen";
import { StaleBanner } from "@/components/ui/primitives";
import type { Schemas } from "@/lib/api/client";
import { isFinished, useJob, useLineup, useMatchup, useRefreshLeague, useTeams } from "@/lib/api/queries";
import { f1 } from "@/lib/format";
import { platformLink, rowTags, weekResult } from "@/lib/lineup-call";

type Line = Schemas["PlayerLine"];
type Lineup = Schemas["LineupOut"];

/** Lineup (spec docs/Specs/Lineup-Screen.md): the call first, then the roster. */
export default function LineupPage() {
  const { league, leagueId, week } = useLeague();
  const lineup = useLineup(leagueId, week);
  const matchup = useMatchup(leagueId, week);
  const teams = useTeams(league?.platform === "espn" ? leagueId : null);
  const check = useCheckBack(leagueId);
  const desktop = useIsDesktop();
  // The tapped player's id, for this league and week only: his line is looked up on each render
  // so the sheet follows live updates and never shows a player from another league or week.
  const [tapped, setTapped] = useState<{ id: number; leagueId: number | null; week: number | null } | null>(null);
  const close = useCallback(() => setTapped(null), []);
  const tap = useCallback((p: Line) => setTapped({ id: p.player_id, leagueId, week }), [leagueId, week]);

  const espnTeam = teams.data?.find((t) => t.id === league?.my_team_id)?.external_id ?? null;
  const link = league ? platformLink(league, espnTeam) : null;

  return (
    // Desktop: a fixed-height area under the score strip (about 70px with its progress bar) and the main padding (14px top,
    // 40px bottom): the title row stays, and the two columns below scroll inside themselves.
    <div className="flex flex-col gap-4 lg:h-[calc(100dvh-8rem)]">
      <TitleRow title="Lineup" week />
      <Gate query={lineup} noRoster={(l) => l.starters.length === 0 && l.bench.length === 0}>
        {(l) => {
          const roster = [...l.starters, ...l.bench];
          const open =
            tapped && tapped.leagueId === leagueId && tapped.week === week
              ? (roster.find((p) => p.player_id === tapped.id) ?? null)
              : null;
          // Desktop: the right column opens on the player the call starts (ADR-128).
          const shown = open ?? (desktop ? (l.swaps[0]?.player_in ?? l.starters[0] ?? null) : null);
          const result = weekResult(l, matchup.data);
          return (
            <div className="lg:grid lg:min-h-0 lg:flex-1 lg:grid-cols-[minmax(0,1fr)_420px] lg:grid-rows-[minmax(0,1fr)] lg:gap-8">
              <div
                data-testid="lineup-column"
                className="flex min-w-0 flex-col lg:-mx-1 lg:-mt-1 lg:overflow-y-auto lg:overscroll-contain lg:px-1 lg:pb-2 lg:pt-1 lg:scrollbar-none [&>*]:shrink-0"
              >
                {check.failed && <StaleBanner asOf={null} onRetry={check.start} />}
                <div className={check.failed ? "mt-2" : undefined}>
                  {result ? (
                    <ResultRow result={result} />
                  ) : l.swaps.length > 0 || l.moves.length > 0 ? (
                    <CallCard lineup={l} link={link} checking={check.checking} onOpen={check.arm} />
                  ) : (
                    <SetRow lineup={l} />
                  )}
                </div>
                {!result && <QuestionableAdvice plans={l.questionable} />}
                <Roster lineup={l} selected={desktop ? shown?.player_id : undefined} onOpen={tap} />
                <UnscoredLine rules={matchup.data?.unsupported_rules ?? []} />
              </div>
              {shown && leagueId != null && week != null && desktop && (
                <PlayerPanel key={shown.player_id} player={shown} leagueId={leagueId} week={week} />
              )}
              {open && leagueId != null && week != null && !desktop && (
                <PlayerSheet player={open} leagueId={leagueId} week={week} onClose={close} />
              )}
            </div>
          );
        }}
      </Gate>
    </div>
  );
}

function Roster({
  lineup: l,
  selected,
  onOpen,
}: {
  lineup: Lineup;
  selected: number | undefined;
  onOpen: (p: Line) => void;
}) {
  const tags = rowTags(l);
  const list = (players: readonly Line[]) => (
    <div className="divide-y divide-line overflow-hidden rounded-[10px] bg-raised shadow-card">
      {players.map((p) => (
        <PlayerRow
          key={p.player_id}
          player={p}
          tag={tags.get(p.player_id)}
          selected={selected === undefined ? undefined : selected === p.player_id}
          onOpen={onOpen}
        />
      ))}
    </div>
  );
  return (
    <>
      <Label title="Starters" note={startersNote(l.starters, l.current_points)} />
      {list(l.starters)}
      {l.bench.length > 0 && (
        <>
          <Label title="Bench" />
          {list(l.bench)}
        </>
      )}
    </>
  );
}

function Label({ title, note }: { title: string; note?: string }) {
  return (
    <h2 className="mb-2 mt-[18px] flex items-baseline justify-between text-[0.84rem] font-bold text-ink-lo">
      {title}
      {note && <span className="nums font-semibold">{note}</span>}
    </h2>
  );
}

/** "proj 102.6" before kickoff, "45.5 so far" during, the total once all are final. */
function startersNote(starters: readonly Line[], projected: number): string {
  const started = starters.filter((p) => p.game_status === "in_progress" || p.game_status === "final");
  if (started.length === 0) return `proj ${f1(projected)}`;
  const sofar = started.reduce((s, p) => s + (p.actual_points ?? p.live_points ?? 0), 0);
  const done = starters.every((p) => p.game_status === "final" || p.game_status === "bye");
  return done ? f1(sofar) : `${f1(sofar)} so far`;
}

/**
 * ADR-124: after the user taps Open Sleeper/ESPN, coming back to this tab refreshes the league,
 * says "Checking…" meanwhile, and on failure keeps the call under the shared banner.
 */
function useCheckBack(leagueId: number | null) {
  const qc = useQueryClient();
  const refresh = useRefreshLeague();
  const [armed, setArmed] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const job = useJob(jobId); // polls until done or failed
  const { mutate } = refresh;

  const start = useCallback(() => {
    if (leagueId != null) mutate(leagueId, { onSuccess: (r) => setJobId(r.job_id) });
  }, [leagueId, mutate]);

  useEffect(() => {
    if (!armed) return;
    const onBack = () => {
      if (document.visibilityState !== "visible") return;
      setArmed(false);
      start();
    };
    document.addEventListener("visibilitychange", onBack);
    return () => document.removeEventListener("visibilitychange", onBack);
  }, [armed, start]);

  const status = jobId ? job.data?.status : undefined;
  useEffect(() => {
    // The sync finished: reload the screens (not the job itself, which would poll again).
    if (status === "done") void qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "job" });
  }, [status, qc]);

  return {
    arm: () => setArmed(true),
    start,
    // A job lookup that fails (worker restarted, API down) is a failed check, not an endless spin.
    checking: refresh.isPending || (jobId != null && !isFinished(job.data) && !job.isError),
    failed: refresh.isError || job.isError || status === "failed",
  };
}
