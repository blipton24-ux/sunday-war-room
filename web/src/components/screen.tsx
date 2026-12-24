"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import { CalendarClock, KeyRound, RefreshCw, UserRound } from "lucide-react";
import Link from "next/link";

import { useLeague } from "@/components/league-context";
import { WeekStepper } from "@/components/shell/week-stepper";
import {
  EmptyState,
  ErrorState,
  ScreenSkeleton,
  StaleBanner,
} from "@/components/ui/primitives";
import { isApiError } from "@/lib/api/client";
import { espnConnectPath } from "@/lib/espn";
import { platformName } from "@/lib/format";

/**
 * Page title (ADR-112): the title with the week switcher on the right when the screen is about
 * one week, and an optional note underneath (no league name: ADR-145).
 */
export function TitleRow({
  title,
  note,
  week = false,
}: {
  title: string;
  note?: React.ReactNode;
  /** Show the week switcher (Home, Lineup, Matchup). */
  week?: boolean;
}) {
  return (
    <div className="mt-1">
      <div className="flex min-h-11 items-center justify-between gap-3">
        <h1 className="page-title">{title}</h1>
        {week && <WeekStepper />}
      </div>
      {/* The league name is not repeated under each title (ADR-145); a screen may add a note. */}
      {note && <p className="mt-0.5 text-[0.84rem] text-ink-lo">{note}</p>}
    </div>
  );
}

/**
 * Renders a screen's data, or the right designed state: loading skeleton, "choose your
 * team", "first sync running", or an error with retry (UI Screens: every screen has them).
 */
export function Gate<T>({
  query,
  noRoster,
  children,
}: {
  query: Pick<UseQueryResult<T>, "data" | "error" | "isLoading"> &
    Partial<Pick<UseQueryResult<T>, "dataUpdatedAt">> & { refetch: () => unknown };
  /** True when the data exists but no roster is stored for this week (a future week). */
  noRoster?: (data: T) => boolean;
  children: (data: T) => React.ReactNode;
}) {
  const { league, week, setWeek, isLoading: leaguesLoading } = useLeague();
  if (leaguesLoading || (query.isLoading && !query.data))
    return <ScreenSkeleton />;
  // A paused league says so first: one paused before its first sync would otherwise read as
  // syncing for good.
  const paused = isApiError(query.error, "credentials_expired") || isApiError(query.error, "espn_disconnected");
  if (!paused && league && league.last_synced_at == null) {
    return (
      <EmptyState icon={RefreshCw} title="Syncing your league">
        We&apos;re pulling {league.name} from {platformName(league.platform)}.
        This page fills in by itself in a moment.
      </EmptyState>
    );
  }
  // A failed refresh with data already on screen keeps the data under a banner (ADR-099).
  const staleBanner =
    query.error && query.data !== undefined && !paused ? (
      <StaleBanner
        asOf={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : null}
        onRetry={() => void query.refetch()}
      />
    ) : null;
  if (query.error && !staleBanner) {
    if (isApiError(query.error, "credentials_expired")) {
      return (
        <EmptyState
          icon={KeyRound}
          title="Reconnect ESPN"
          action={
            <Link
              href={espnConnectPath()}
              className="rounded-md bg-brand px-4 py-3 font-extrabold text-on-brand"
            >
              Reconnect ESPN
            </Link>
          }
        >
          Your ESPN sign-in for {league?.name ?? "this league"} expired. ESPN
          signs you out when you log out or change your password. Copy your two
          cookies again to pick up where you left off.
        </EmptyState>
      );
    }
    if (isApiError(query.error, "espn_disconnected")) {
      return (
        <EmptyState
          icon={KeyRound}
          title="ESPN is disconnected"
          action={
            <Link href={espnConnectPath()} className="rounded-md bg-brand px-4 py-3 font-extrabold text-on-brand">
              Connect ESPN
            </Link>
          }
        >
          {league?.name ?? "This league"} is paused because you disconnected ESPN. Connect it again to pick up
          where you left off.
        </EmptyState>
      );
    }
    if (isApiError(query.error, "team_not_chosen")) {
      return (
        <EmptyState
          icon={UserRound}
          title="Which team is yours?"
          action={
            <Link
              href="/settings"
              className="rounded-md bg-brand px-4 py-3 font-extrabold text-on-brand"
            >
              Choose my team
            </Link>
          }
        >
          Pick your team in {league?.name ?? "this league"} so we can show your
          lineup and matchup.
        </EmptyState>
      );
    }
    if (isApiError(query.error, "not_synced")) {
      return (
        <EmptyState icon={RefreshCw} title="Syncing your league">
          The first sync is still running. This page fills in by itself in a
          moment.
        </EmptyState>
      );
    }
    return (
      <ErrorState
        message={
          isApiError(query.error)
            ? query.error.message
            : "Couldn't load this screen."
        }
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data === undefined) return <ScreenSkeleton />;
  if (noRoster?.(query.data)) {
    const current = league?.current_week;
    return (
      <EmptyState
        icon={CalendarClock}
        title={`Week ${week} isn't here yet`}
        action={
          current && current !== week ? (
            <button
              onClick={() => setWeek(current)}
              className="font-semibold text-accent"
            >
              Back to Week {current}
            </button>
          ) : undefined
        }
      >
        Lineups for a week appear once it becomes the current week in your
        league.
      </EmptyState>
    );
  }
  return (
    <>
      {staleBanner}
      {children(query.data)}
    </>
  );
}
