"use client";

/**
 * Data hooks for client components. Every call goes to this origin's /api/v1 pass-through
 * (ADR-036), so the browser never holds an API token.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo } from "react";

import { lineupIsLive } from "../lineup-call";
import { createApiClient, unwrap, type Schemas } from "./client";

// Relative base URL: requests go to the same origin that served the page.
export const browserApi = createApiClient({ baseUrl: "" });

export const keys = {
  me: ["me"] as const,
  home: ["home"] as const,
  leagues: ["leagues"] as const,
  teams: (leagueId: number) => ["teams", leagueId] as const,
  matchup: (leagueId: number, week: number, teamId: number | null = null) =>
    ["matchup", leagueId, week, teamId] as const,
  scoreboard: (leagueId: number, week: number) => ["scoreboard", leagueId, week] as const,
  lineup: (leagueId: number, week: number) => ["lineup", leagueId, week] as const,
  accuracy: (leagueId: number) => ["accuracy", leagueId] as const,
  player: (playerId: number, leagueId: number, week: number) => ["player", playerId, leagueId, week] as const,
  job: (jobId: string) => ["job", jobId] as const,
  waivers: (leagueId: number, horizon: WaiverHorizon) => ["waivers", leagueId, horizon] as const,
  rankings: (leagueId: number, horizon: WaiverHorizon) => ["rankings", leagueId, horizon] as const,
  tradeRosters: (leagueId: number) => ["trade-rosters", leagueId] as const,
  tradeIdeas: (leagueId: number, maxLoss: number) => ["trade-ideas", leagueId, maxLoss] as const,
};

export function useTradeRosters(leagueId: number | null) {
  return useQuery({
    queryKey: keys.tradeRosters(leagueId ?? 0),
    enabled: leagueId != null,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/trades/rosters", {
          params: { path: { league_id: leagueId! } },
        }),
      ),
  });
}

export function useTradeIdeas(leagueId: number | null, maxLoss: number) {
  return useQuery({
    queryKey: keys.tradeIdeas(leagueId ?? 0, maxLoss),
    enabled: leagueId != null,
    placeholderData: (previous) => previous, // keep the list on screen while the slider moves
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/trades/suggestions", {
          params: { path: { league_id: leagueId! }, query: { max_loss: maxLoss } },
        }),
      ),
  });
}

export function useEvaluateTrade(leagueId: number | null) {
  return useMutation({
    mutationFn: (body: Schemas["TradeEvaluateIn"]) =>
      unwrap(
        browserApi.POST("/api/v1/leagues/{league_id}/trades/evaluate", {
          params: { path: { league_id: leagueId! } },
          body,
        }),
      ),
  });
}

export type WaiverHorizon = "ros" | "week";

export function useWaivers(leagueId: number | null, horizon: WaiverHorizon) {
  return useQuery({
    queryKey: keys.waivers(leagueId ?? 0, horizon),
    enabled: leagueId != null,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/waivers", {
          params: { path: { league_id: leagueId! }, query: { horizon } },
        }),
      ),
  });
}

/** Home across every league the user follows (ADR-118 to ADR-122). */
export function useHome() {
  return useQuery({
    queryKey: keys.home,
    staleTime: 2 * 60_000, // one request covers every league; changes invalidate it
    queryFn: () => unwrap(browserApi.GET("/api/v1/home")),
  });
}

export function useMe() {
  return useQuery({
    queryKey: keys.me,
    queryFn: () => unwrap(browserApi.GET("/api/v1/me")),
  });
}

export function useLeagues() {
  return useQuery({
    queryKey: keys.leagues,
    queryFn: () => unwrap(browserApi.GET("/api/v1/leagues")),
    // Poll while any league is syncing so "syncing…" turns into fresh data on its own.
    refetchInterval: (q) =>
      q.state.data?.some((l) => l.sync_status === "queued" || l.sync_status === "running") ? 2000 : false,
  });
}

export function useTeams(leagueId: number | null) {
  return useQuery({
    queryKey: keys.teams(leagueId ?? 0),
    enabled: leagueId != null,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/teams", {
          params: { path: { league_id: leagueId! } },
        }),
      ),
  });
}

/** While a game in the matchup is live, re-fetch every 45 s (ADR-045); otherwise never. */
export const LIVE_REFETCH_MS = 45_000;
const FILL_IN_REFETCH_MS = 20_000;

/** The user's matchup, or with `teamId` any pair in the league seen from that team (ADR-132). */
export function useMatchup(leagueId: number | null, week: number | null, teamId: number | null = null) {
  return useQuery({
    queryKey: keys.matchup(leagueId ?? 0, week ?? 0, teamId),
    enabled: leagueId != null && week != null,
    refetchInterval: (q) => (q.state.data?.live ? LIVE_REFETCH_MS : false),
    refetchIntervalInBackground: false, // a hidden tab doesn't poll
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/matchup", {
          params: {
            path: { league_id: leagueId! },
            query: { week: week!, ...(teamId != null && { team_id: teamId }) },
          },
        }),
      ),
  });
}

/** Around the league: every matchup of the week (ADR-132). Polls while any game is live. */
export function useScoreboard(leagueId: number | null, week: number | null) {
  return useQuery({
    queryKey: keys.scoreboard(leagueId ?? 0, week ?? 0),
    enabled: leagueId != null && week != null,
    refetchInterval: (q) => (q.state.data?.games.some((g) => g.state === "live") ? LIVE_REFETCH_MS : false),
    refetchIntervalInBackground: false,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/scoreboard", {
          params: { path: { league_id: leagueId! }, query: { week: week! } },
        }),
      ),
  });
}

/** Polls like the matchup while any of the user's players is mid-game, so live points move. */
export function useLineup(leagueId: number | null, week: number | null) {
  return useQuery({
    queryKey: keys.lineup(leagueId ?? 0, week ?? 0),
    enabled: leagueId != null && week != null,
    refetchInterval: (q) => (lineupIsLive(q.state.data) ? LIVE_REFETCH_MS : false),
    refetchIntervalInBackground: false,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/lineup", {
          params: { path: { league_id: leagueId! }, query: { week: week! } },
        }),
      ),
  });
}

export function useAccuracy(leagueId: number | null) {
  return useQuery({
    queryKey: keys.accuracy(leagueId ?? 0),
    enabled: leagueId != null,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/accuracy", {
          params: { path: { league_id: leagueId! } },
        }),
      ),
    // past weeks fill in as a separate job after a league connects: look again until they're in
    refetchInterval: (q) => (q.state.data?.filling_in ? FILL_IN_REFETCH_MS : false),
    refetchIntervalInBackground: false,
  });
}

export function usePlayerProjection(playerId: number, leagueId: number | null, week: number | null, enabled: boolean) {
  return useQuery({
    queryKey: keys.player(playerId, leagueId ?? 0, week ?? 0),
    enabled: enabled && leagueId != null && week != null,
    staleTime: LIVE_REFETCH_MS,
    // Mid-game an open sheet keeps up with his points, like Lineup and Matchup (ADR-154).
    refetchInterval: (q) => (q.state.data?.player.game_status === "in_progress" ? LIVE_REFETCH_MS : false),
    refetchIntervalInBackground: false,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/players/{player_id}/projection", {
          params: { path: { player_id: playerId }, query: { league_id: leagueId!, week: week! } },
        }),
      ),
  });
}

/** Polls a background job until it is done or failed. */
export function useJob(jobId: string | null) {
  return useQuery({
    queryKey: keys.job(jobId ?? ""),
    enabled: jobId != null,
    queryFn: () => unwrap(browserApi.GET("/api/v1/jobs/{job_id}", { params: { path: { job_id: jobId! } } })),
    // Stop once the job ends, or once looking it up fails (the screen shows that as failed).
    refetchInterval: (q) => (q.state.status === "error" || isFinished(q.state.data) ? false : 1000),
  });
}

export function isFinished(job: Schemas["JobOut"] | undefined): boolean {
  return job?.status === "done" || job?.status === "failed";
}

// --------------------------------------------------------------------------- mutations
export function useConnectSleeper() {
  return useMutation({
    mutationFn: (username: string) =>
      unwrap(browserApi.POST("/api/v1/platforms/sleeper/connect", { body: { username } })),
  });
}

/** Ask ESPN (through the worker) whether a pasted league link is a public league. */
export function useProbeEspn() {
  return useMutation({
    mutationFn: (link: string) => unwrap(browserApi.POST("/api/v1/platforms/espn/probe", { body: { link } })),
  });
}

/** Save the user's two ESPN cookies (encrypted by the API) and list their leagues. */
export function useConnectEspn() {
  return useMutation({
    mutationFn: (cookies: { espn_s2: string; swid: string }) =>
      unwrap(browserApi.POST("/api/v1/platforms/espn/credentials", { body: cookies })),
  });
}

export function useDisconnectEspn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(browserApi.DELETE("/api/v1/platforms/espn")),
    onSuccess: () => qc.invalidateQueries(),
  });
}

/** Email the signed-in user a link to finish the ESPN cookie step on a computer. */
export function useEmailEspnLink() {
  return useMutation({
    mutationFn: async () => {
      const response = await fetch("/api/espn-link", { method: "POST" });
      if (!response.ok) {
        const body = (await response.json().catch(() => null)) as { detail?: string } | null;
        throw new Error(body?.detail ?? "Couldn't send the email. Try again.");
      }
    },
  });
}

export function useFollowLeague() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ platform, externalId }: { platform: "sleeper" | "espn"; externalId: string }) =>
      unwrap(
        browserApi.POST("/api/v1/leagues", {
          body: { platform, external_id: externalId },
        }),
      ),
    onSuccess: () => qc.invalidateQueries(), // a new league reaches every screen, Home too
  });
}

/** The owner's model preview switch (ADR-081): every screen refetches with the other model. */
export function useSetPreview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (on: boolean) => unwrap(browserApi.PATCH("/api/v1/me/preview", { body: { on } })),
    onSuccess: () => qc.invalidateQueries(),
  });
}

export function useSetMyTeam() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ leagueId, teamId }: { leagueId: number; teamId: number }) =>
      unwrap(
        browserApi.PATCH("/api/v1/leagues/{league_id}", {
          params: { path: { league_id: leagueId } },
          body: { my_team_id: teamId },
        }),
      ),
    onSuccess: () => qc.invalidateQueries(),
  });
}

export function useUnfollowLeague() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (leagueId: number) =>
      unwrap(
        browserApi.DELETE("/api/v1/leagues/{league_id}", {
          params: { path: { league_id: leagueId } },
        }),
      ),
    onSuccess: () => qc.invalidateQueries(),
  });
}

export function useRefreshLeague() {
  return useMutation({
    mutationFn: (leagueId: number) =>
      unwrap(
        browserApi.POST("/api/v1/leagues/{league_id}/refresh", {
          params: { path: { league_id: leagueId } },
        }),
      ),
  });
}

export function useDeleteAccount() {
  return useMutation({
    mutationFn: () => unwrap(browserApi.DELETE("/api/v1/me")),
  });
}

/**
 * Each player's position rank and 0-100 value, from Rankings over the rest of the season, by
 * player id (ADR-145). One cached request per league, shared by the player sheet and Waivers.
 */
export function useRankValues(leagueId: number | null): Map<number, Schemas["RankedPlayer"]> {
  const { data } = useRankings(leagueId, "ros");
  return useMemo(() => new Map((data?.players ?? []).map((p) => [p.player.player_id, p])), [data]);
}

export function useRankings(leagueId: number | null, horizon: WaiverHorizon) {
  return useQuery({
    queryKey: keys.rankings(leagueId ?? 0, horizon),
    enabled: leagueId != null,
    queryFn: () =>
      unwrap(
        browserApi.GET("/api/v1/leagues/{league_id}/rankings", {
          params: { path: { league_id: leagueId! }, query: { horizon } },
        }),
      ),
  });
}
