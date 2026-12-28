"use client";

import { LeagueProvider } from "@/components/league-context";
import { MatchupFocusProvider } from "@/components/matchup-focus";

import { ScoreStrip } from "./header";
import { BottomNav, Sidebar } from "./nav";
import { OfflineBanner } from "./offline-banner";
import { PreviewBanner } from "./preview-banner";
import { PullToRefresh } from "./pull-to-refresh";
import { ReconnectBanner } from "./reconnect-banner";
import { RefreshProvider } from "./refresh";

/**
 * The app shell (ADR-112): on a phone, the score strip on top, the page, and four tabs floating
 * at the bottom (ADR-172); from 1024 px, a sidebar on the left and the score strip over the page (ADR-104).
 */
export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <LeagueProvider>
      <RefreshProvider>
      <MatchupFocusProvider>
        <div className="lg:flex">
          <Sidebar />
          <div className="min-w-0 flex-1">
            <ScoreStrip />
            <div className="mx-auto flex max-w-[1600px] flex-col gap-2 px-4 empty:hidden lg:px-8">
              <OfflineBanner />
              <ReconnectBanner />
              <PreviewBanner />
            </div>
            <main className="mx-auto flex max-w-[1600px] flex-col gap-4 px-4 pb-[var(--dock-clear)] lg:px-8 pt-3.5 lg:pb-10">
              {children}
            </main>
          </div>
        </div>
        <BottomNav />
        <PullToRefresh />
      </MatchupFocusProvider>
      </RefreshProvider>
    </LeagueProvider>
  );
}
