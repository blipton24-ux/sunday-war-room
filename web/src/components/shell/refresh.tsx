"use client";

/**
 * The one "Refresh league" state, held by the app shell so a sync still reports, and the screens
 * still refetch, after the screen that started it has gone. One sync at a time.
 */
import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useState } from "react";

import { useLeague } from "@/components/league-context";
import { useToast } from "@/components/ui/toast";
import { isApiError } from "@/lib/api/client";
import { isFinished, useJob, useLeagues, useRefreshLeague } from "@/lib/api/queries";

interface Refresh {
  /** Sync the league the screens are showing (the desktop menu and the More sheet). */
  refresh: () => void;
  /** Sync a given one (Settings). */
  refreshLeague: (leagueId: number) => void;
  busy: boolean;
  /** The league being synced while `busy`. */
  refreshingId: number | null;
}

const RefreshContext = createContext<Refresh | null>(null);

export function RefreshProvider({ children }: { children: React.ReactNode }) {
  return <RefreshContext.Provider value={useRefreshState()}>{children}</RefreshContext.Provider>;
}

export function useRefreshAction(): Refresh {
  const state = useContext(RefreshContext);
  if (!state) throw new Error("useRefreshAction needs the RefreshProvider");
  return state;
}

function useRefreshState(): Refresh {
  const { leagueId, leagues } = useLeague();
  const { refetch: refetchLeagues } = useLeagues();
  const mutation = useRefreshLeague();
  const [jobId, setJobId] = useState<string | null>(null);
  const [target, setTarget] = useState<number | null>(null);
  const job = useJob(jobId);
  const qc = useQueryClient();
  const toast = useToast();

  const followed = leagues.some((l) => l.id === target);

  useEffect(() => {
    if (!jobId) return;
    // Unfollowed while we watched: the job is no longer ours to ask about, and nothing failed.
    if (!followed) {
      setJobId(null);
      return;
    }
    let dropped = false;
    const report = (done: boolean) => {
      toast(done ? "League updated" : "Sync failed. Try again in a minute.");
      if (done) void qc.invalidateQueries();
      setJobId(null);
    };
    if (isFinished(job.data)) report(job.data?.status === "done");
    else if (job.isError) {
      // Losing track of the job counts as failed, or the button would stay busy for good. Ask for
      // the leagues first: an unfollow is what makes a job disappear.
      void refetchLeagues().then(({ data }) => {
        if (!dropped && data?.some((l) => l.id === target) !== false) report(false);
      });
    }
    return () => {
      dropped = true;
    };
  }, [job.data, job.isError, jobId, followed, target, refetchLeagues, qc, toast]);

  function refreshLeague(id: number) {
    setTarget(id);
    mutation.mutate(id, {
      onSuccess: (r) => {
        setJobId(r.job_id);
        toast("Syncing in the background…");
        void qc.invalidateQueries({ queryKey: ["leagues"] });
      },
      onError: (e) => toast(isApiError(e) ? e.message : "Couldn't start a sync"),
    });
  }

  const busy = mutation.isPending || jobId != null;
  return {
    busy,
    refreshingId: busy ? target : null,
    refreshLeague,
    refresh: () => {
      if (leagueId != null) refreshLeague(leagueId);
    },
  };
}
