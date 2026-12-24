"use client";

import { useRouter } from "next/navigation";
import { useId } from "react";

import { ConfirmDialog } from "@/components/ui/menu";
import { useToast } from "@/components/ui/toast";
import type { Schemas } from "@/lib/api/client";
import { useTeams, useUnfollowLeague } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { isSyncing, loadState, panelLine, pauseAction, pauseReason } from "@/lib/settings";

import { PanelHead, type PanelVariant } from "./panel";
import { ActionLink, DANGER_LINK, SECONDARY } from "./parts";

export function LeaguePanel({
  league,
  variant,
  titleId,
  online,
  savingTeamId,
  saveFailed,
  onSaveTeam,
  refreshing,
  refreshBusy,
  onRefresh,
  onClose,
}: {
  league: Schemas["LeagueOut"];
  variant: PanelVariant;
  titleId?: string;
  online: boolean;
  /** The team being saved for this league, else null. */
  savingTeamId: number | null;
  saveFailed: boolean;
  onSaveTeam: (teamId: number) => void;
  /** This league is syncing. */
  refreshing: boolean;
  /** Some league is: one sync at a time. */
  refreshBusy: boolean;
  onRefresh: () => void;
  onClose?: () => void;
}) {
  const teams = useTeams(league.id);
  const unfollow = useUnfollowLeague();
  const toast = useToast();
  const router = useRouter();
  const selectId = useId();
  const dock = variant === "dock";
  const reason = pauseReason(league);
  const load = loadState(teams);
  const syncing = refreshing || isSyncing(league);

  async function confirmUnfollow() {
    // Awaited, not passed to mutate(): this panel goes when the list refreshes, and a callback
    // attached to a component that has gone is never called.
    try {
      await unfollow.mutateAsync(league.id);
      toast("League removed");
      onClose?.();
      router.refresh(); // the signed-in layout sends you to connect a league if none are left
    } catch {
      toast("Couldn't remove the league. Try again.");
    }
  }

  const unfollowButton = (
    <ConfirmDialog
      title={`Unfollow ${league.name}?`}
      description="You can add it back anytime."
      confirmLabel="Unfollow"
      busyLabel="Unfollowing…"
      onConfirm={confirmUnfollow}
      trigger={
        <button type="button" className={DANGER_LINK} disabled={!online}>
          Unfollow
        </button>
      }
    />
  );

  const picker =
    load === "failed" ? (
      <div role="alert" className="flex min-w-0 flex-1 items-center gap-2">
        <span className="min-w-0 flex-1 text-sm font-bold text-bad">Couldn&apos;t load teams.</span>
        <button type="button" className={SECONDARY} onClick={() => void teams.refetch()}>
          Try again
        </button>
      </div>
    ) : (
      <select
        id={selectId}
        aria-label="My team"
        value={savingTeamId ?? league.my_team_id ?? ""}
        disabled={!teams.data?.length || savingTeamId != null || !online}
        aria-busy={savingTeamId != null}
        onChange={(e) => onSaveTeam(Number(e.target.value))}
        className="h-[46px] w-full min-w-0 flex-1 text-ellipsis rounded-md border border-line bg-raised px-2.5 disabled:bg-overlay disabled:text-ink-lo"
      >
        <option value="" disabled>
          {!teams.data ? "Loading teams…" : teams.data.length ? "Choose your team" : "Teams not synced yet"}
        </option>
        {teams.data?.map((t) => (
          <option key={t.id} value={t.id}>
            {t.name}
            {t.owner_name ? ` (${t.owner_name})` : ""}
          </option>
        ))}
      </select>
    );

  const label = (
    <div className={cn("flex justify-between gap-2 text-[0.84rem] font-bold", dock ? "mb-1.5" : "mb-1.5 mt-4")}>
      <label htmlFor={selectId} className="text-ink-lo">
        My team
      </label>
      {savingTeamId != null && <span className="text-ink-lo">Saving…</span>}
      {dock && saveFailed && (
        <span role="alert" className="text-bad">
          Couldn&apos;t save. Try again.
        </span>
      )}
    </div>
  );

  const button = cn(SECONDARY, "h-[46px]", dock ? "w-29 px-2" : "mt-3 w-full");
  const paused = pauseAction(league);
  const action = paused ? (
    <ActionLink href={paused.href} disabled={!online} className={button}>
      {paused.label}
      {dock ? <span className="sr-only"> ESPN</span> : " ESPN"}
    </ActionLink>
  ) : (
    <button type="button" className={button} onClick={onRefresh} disabled={syncing || refreshBusy || !online}>
      {syncing ? "Syncing…" : dock ? "Refresh" : "Refresh league"}
    </button>
  );

  return (
    <>
      <PanelHead title={league.name} titleId={titleId} variant={variant} onClose={onClose} action={unfollowButton} />
      <p className={cn("text-[0.8rem]", dock && reason && online ? "font-bold text-warn" : "text-ink-lo")}>
        {panelLine(league, { offline: !online })}
      </p>
      {dock ? (
        <div className="mt-auto">
          {label}
          <div className="flex gap-2">
            {picker}
            {action}
          </div>
        </div>
      ) : (
        <>
          {reason && (
            <p className="mt-3 text-[0.8rem] font-bold text-warn">
              Paused until you {reason === "expired" ? "reconnect" : "connect"} ESPN.
            </p>
          )}
          {label}
          <div className="flex">{picker}</div>
          {saveFailed && (
            <p role="alert" className="mt-3 text-[0.84rem] font-bold text-bad">
              Couldn&apos;t save. Try again.
            </p>
          )}
          {action}
          <div className="mt-4 border-t border-line pt-2">{unfollowButton}</div>
        </>
      )}
    </>
  );
}
