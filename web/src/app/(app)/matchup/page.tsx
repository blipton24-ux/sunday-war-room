"use client";

import { useCallback, useRef, useState } from "react";

import { useLeague } from "@/components/league-context";
import { UnscoredLine } from "@/components/lineup-call";
import { AroundTheLeague, BackToMine, Benches, HeadToHead } from "@/components/matchup";
import { useMatchupFocus } from "@/components/matchup-focus";
import { cn } from "@/lib/cn";
import { PlayerPanel, PlayerSheet, useIsDesktop } from "@/components/player/player-sheet";
import { Gate } from "@/components/screen";
import type { Schemas } from "@/lib/api/client";
import { useMatchup, useScoreboard } from "@/lib/api/queries";
import { benchOf } from "@/lib/matchup";
import { useFillHeight } from "@/lib/use-fill-height";

type Line = Schemas["PlayerLine"];

/**
 * Matchup (spec docs/Specs/Matchup-Screen.md): the scoreboard is the score strip grown at the top
 * (shell), then the starters head to head, Benches folded, the unscored-rules line and Around the
 * league. On desktop the league list sits in the right column; a tapped player's sheet replaces it
 * there until it is closed.
 */
export default function MatchupPage() {
  const { league, leagueId, week } = useLeague();
  const focus = useMatchupFocus();
  const matchup = useMatchup(leagueId, week, focus.teamId);
  const board = useScoreboard(leagueId, week);
  const desktop = useIsDesktop();
  // The tapped player, for this league and week only; his line is looked up on each render so the
  // sheet follows live updates and never shows a player from another league or week.
  const [tapped, setTapped] = useState<{ id: number; leagueId: number | null; week: number | null } | null>(null);
  const close = useCallback(() => setTapped(null), []);
  const tap = useCallback((p: Line) => setTapped({ id: p.player_id, leagueId, week }), [leagueId, week]);
  const games = board.data?.games ?? [];
  // Desktop: the scoreboard stays put and the two columns scroll on their own, each ending at the
  // bottom of the window (owner, 2026-12-20).
  const frame = useRef<HTMLDivElement>(null);
  // 40 px = the page's bottom padding, so the window itself never scrolls (and the scoreboard stays).
  const frameHeight = useFillHeight(frame, desktop && matchup.data != null, 40);

  return (
    <div className="mt-1">
      <h1 className="sr-only">Matchup</h1>
      <Gate query={matchup} noRoster={(m) => m.me.starters.length === 0}>
        {(m) => {
          const everyone = [
            ...m.me.starters,
            ...benchOf(m.me),
            ...(m.opponent?.starters ?? []),
            ...benchOf(m.opponent ?? undefined),
          ];
          const open =
            tapped && tapped.leagueId === leagueId && tapped.week === week
              ? (everyone.find((p) => p.player_id === tapped.id) ?? null)
              : null;
          const league_ = (
            <AroundTheLeague
              games={games}
              week={m.week}
              onOpen={(teamId) => {
                focus.open(teamId);
                close();
                window.scrollTo({ top: 0 });
                frame.current?.querySelector("[data-testid=matchup-main]")?.scrollTo({ top: 0 });
              }}
            />
          );
          return (
            <div
              ref={frame}
              style={frameHeight ? { height: frameHeight } : undefined}
              // A player's panel gets the same 420 px as on the other screens, so his card isn't cut.
              className={cn(
                "lg:grid lg:grid-rows-[minmax(0,1fr)] lg:gap-6",
                open ? "lg:grid-cols-[minmax(0,1fr)_420px]" : "lg:grid-cols-[minmax(0,1fr)_340px]",
              )}
            >
              <div
                data-testid="matchup-main"
                className="flex min-w-0 flex-col lg:-mx-1 lg:min-h-0 lg:overflow-y-auto [&>*]:shrink-0 lg:overscroll-contain lg:px-1 lg:pb-2 lg:scrollbar-none"
              >
                {m.clock_source === "kickoff_estimate" && (
                  <p
                    role="status"
                    className="mb-3 rounded-md border border-line bg-raised px-3 py-2 text-[0.84rem] text-ink-lo"
                  >
                    Game clocks are down: time left is estimated. Scores are live.
                  </p>
                )}
                {focus.teamId != null && <BackToMine onBack={focus.back} />}
                {m.opponent ? (
                  <>
                    <HeadToHead matchup={m} userTeamId={league?.my_team_id} onOpen={tap} />
                    <Benches matchup={m} userTeamId={league?.my_team_id} onOpen={tap} />
                  </>
                ) : (
                  <p className="rounded-[10px] border border-line bg-raised px-3 py-3 text-[0.9rem] text-ink-mid">
                    No game for you this week.
                  </p>
                )}
                <UnscoredLine rules={m.unsupported_rules} />
                <div className="lg:hidden">{league_}</div>
              </div>
              {/* Desktop: the right column (an open player's panel, or the league) scrolls on its own. */}
              <div
                data-testid="matchup-side"
                className="hidden lg:block lg:min-h-0 lg:overflow-y-auto lg:overscroll-contain lg:scrollbar-none"
              >
                {open && desktop && leagueId != null && week != null ? (
                  <PlayerPanel key={open.player_id} player={open} leagueId={leagueId} week={week} onClose={close} />
                ) : (
                  league_
                )}
              </div>
              {open && !desktop && leagueId != null && week != null && (
                <PlayerSheet player={open} leagueId={leagueId} week={week} onClose={close} />
              )}
            </div>
          );
        }}
      </Gate>
    </div>
  );
}
