"use client";

/**
 * Which matchup the Matchup screen is showing (ADR-132): the user's own, or another pair opened
 * from Around the league. The score strip reads it too, so the grown strip and the rows always
 * show the same pair. It applies only to one league, one week and the Matchup screen; leaving
 * any of them goes back to the user's own matchup.
 */
import { usePathname } from "next/navigation";
import { createContext, useCallback, useContext, useMemo, useState } from "react";

import { useLeague } from "@/components/league-context";

interface FocusState {
  /** The team whose matchup is open; null = the user's own. */
  teamId: number | null;
  open: (teamId: number) => void;
  back: () => void;
}

const FocusContext = createContext<FocusState | null>(null);

export function MatchupFocusProvider({ children }: { children: React.ReactNode }) {
  const { leagueId, week } = useLeague();
  const onMatchup = usePathname() === "/matchup";
  const [picked, setPicked] = useState<{ teamId: number; leagueId: number | null; week: number | null } | null>(null);
  if (!onMatchup && picked) setPicked(null); // leaving the screen goes back to the user's own
  const active = picked && onMatchup && picked.leagueId === leagueId && picked.week === week ? picked.teamId : null;
  const open = useCallback((teamId: number) => setPicked({ teamId, leagueId, week }), [leagueId, week]);
  const back = useCallback(() => setPicked(null), []);
  const value = useMemo(() => ({ teamId: active, open, back }), [active, open, back]);
  return <FocusContext.Provider value={value}>{children}</FocusContext.Provider>;
}

export function useMatchupFocus(): FocusState {
  const ctx = useContext(FocusContext);
  if (!ctx) throw new Error("useMatchupFocus must be used inside <MatchupFocusProvider>");
  return ctx;
}
