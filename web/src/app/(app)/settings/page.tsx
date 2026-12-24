"use client";

/**
 * Settings (ADR-161, ADR-162): leagues and platform logins first, then appearance, the app and
 * the account. A league or ESPN opens a panel: a sheet on a phone, the top of the right column on
 * desktop.
 */
import { useCallback, useId, useState } from "react";

import { InstallCard } from "@/components/install-card";
import { useIsDesktop } from "@/components/player/player-sheet";
import { TitleRow } from "@/components/screen";
import { AccountCard } from "@/components/settings/account-card";
import { ConnectionsCard, espnOpens } from "@/components/settings/connections-card";
import { EspnPanel } from "@/components/settings/espn-panel";
import { LeaguePanel } from "@/components/settings/league-panel";
import { LeaguesCard } from "@/components/settings/leagues-card";
import { DOCK, type PanelVariant } from "@/components/settings/panel";
import { ListCard, LoadError, LoadingRows, Section } from "@/components/settings/parts";
import { PreviewCard } from "@/components/settings/preview-card";
import { ThemePicker } from "@/components/settings/theme-picker";
import { useRefreshAction } from "@/components/shell/refresh";
import { Skeleton } from "@/components/ui/primitives";
import { BottomSheet } from "@/components/ui/sheet";
import { useToast } from "@/components/ui/toast";
import type { Schemas } from "@/lib/api/client";
import { useLeagues, useMe, useSetMyTeam } from "@/lib/api/queries";
import { espnState, type EspnState, loadState, type Selection, shownSelection } from "@/lib/settings";
import { useOnline } from "@/lib/use-online";

export default function SettingsPage() {
  const me = useMe();
  const leagues = useLeagues();
  const online = useOnline();
  const desktop = useIsDesktop();
  const toast = useToast();
  const refresh = useRefreshAction();
  const setTeam = useSetMyTeam();
  const [selected, setSelected] = useState<Selection | null>(null);
  const titleId = useId();

  const meLoad = loadState(me);
  const leaguesLoad = loadState(leagues);
  const list = leagues.data ?? [];
  const espn = espnState(me.data?.platforms ?? []);
  const shown = shownSelection(
    selected,
    list.map((l) => l.id),
    espnOpens(espn),
  );
  // A phone shows a panel only once a row is tapped; desktop always shows one.
  const open = desktop ? shown : selected != null && selected === shown ? shown : null;

  const close = useCallback(() => setSelected(null), []);
  function show(next: Selection) {
    // An old "couldn't save" doesn't follow you to another panel; a save still under way stays.
    if (!setTeam.isPending) setTeam.reset();
    setSelected(next);
  }

  async function saveTeam(leagueId: number, teamId: number) {
    try {
      await setTeam.mutateAsync({ leagueId, teamId });
      toast("Team saved");
    } catch {
      // Always said here too: the panel, or this whole screen, may be gone by now.
      toast("Couldn't save the team. Try again.");
    }
  }

  const panel = (variant: PanelVariant, fallback?: React.ReactNode) => (
    <SelectedPanel
      variant={variant}
      open={open}
      leagues={list}
      espn={espn}
      online={online}
      titleId={titleId}
      setTeam={setTeam}
      onSaveTeam={saveTeam}
      refresh={refresh}
      onClose={variant === "sheet" ? close : undefined}
      fallback={fallback}
    />
  );

  return (
    <>
      <TitleRow title="Settings" />
      <div className="flex flex-col gap-5 lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(380px,420px)] lg:items-start lg:gap-6 xl:gap-8">
        <div className="flex min-w-0 flex-col gap-5">
          <Section title="Leagues">
            {leaguesLoad === "ready" ? (
              <LeaguesCard leagues={list} selected={shown} desktop={desktop} online={online} onOpen={show} />
            ) : leaguesLoad === "loading" ? (
              <LoadingRows label="Loading leagues" rows={3} />
            ) : (
              <ListCard>
                <LoadError what="leagues" onRetry={() => void leagues.refetch()} />
              </ListCard>
            )}
          </Section>
          <Section title="Connections">
            {meLoad === "ready" ? (
              <ConnectionsCard
                sleeper={me.data!.sleeper_username}
                espn={espn}
                selected={shown === "espn"}
                desktop={desktop}
                online={online}
                onOpenEspn={() => show("espn")}
              />
            ) : meLoad === "loading" ? (
              <LoadingRows label="Loading connections" rows={2} />
            ) : (
              <ListCard>
                <LoadError what="connections" onRetry={() => void me.refetch()} />
              </ListCard>
            )}
          </Section>
          <Section title="Appearance">
            <div className="flex flex-col gap-3">
              <ThemePicker />
              <InstallCard quiet={espn === "expired"} />
            </div>
          </Section>
        </div>

        {/* Stays in view beside a long list of leagues, and scrolls on its own (ADR-104). */}
        <div className="flex min-w-0 flex-col gap-5 lg:sticky lg:top-[calc(var(--header-h,64px)+14px)] lg:max-h-[calc(100dvh-var(--header-h,64px)-28px)] lg:overflow-y-auto lg:p-px">
          {desktop && (
            <Section title={shown === "espn" ? "Connection" : "League"}>
              <div role="region" aria-label="Selected" className={DOCK}>
                {panel(
                  "dock",
                  leaguesLoad === "loading" ? (
                    <Skeleton className="m-auto h-24 w-full bg-high" />
                  ) : (
                    <p className="m-auto text-sm text-ink-lo">
                      {leaguesLoad === "failed" ? "Nothing to show yet." : "No leagues yet."}
                    </p>
                  ),
                )}
              </div>
            </Section>
          )}
          {me.data?.is_owner && me.data.preview_version && (
            <Section title="Model preview">
              <PreviewCard on={me.data.preview_model ?? false} version={me.data.preview_version} online={online} />
            </Section>
          )}
          <Section title="Account">
            <AccountCard me={me} online={online} />
          </Section>
        </div>
      </div>

      {!desktop && open != null && (
        <BottomSheet
          onClose={close}
          labelledBy={titleId}
          className="max-h-[88%] pb-[max(2rem,env(safe-area-inset-bottom))]"
          trapFocus
        >
          {panel("sheet")}
        </BottomSheet>
      )}
    </>
  );
}

/** The league or ESPN panel for what's selected; `fallback` when there is nothing to show. */
function SelectedPanel({
  variant,
  open,
  leagues,
  espn,
  online,
  titleId,
  setTeam,
  onSaveTeam,
  refresh,
  onClose,
  fallback = null,
}: {
  variant: PanelVariant;
  open: Selection | null;
  leagues: readonly Schemas["LeagueOut"][];
  espn: EspnState;
  online: boolean;
  titleId: string;
  setTeam: ReturnType<typeof useSetMyTeam>;
  onSaveTeam: (leagueId: number, teamId: number) => Promise<void>;
  refresh: ReturnType<typeof useRefreshAction>;
  onClose?: () => void;
  fallback?: React.ReactNode;
}) {
  const shared = { variant, online, titleId, onClose };
  if (open === "espn") return <EspnPanel state={espn} {...shared} />;
  const league = leagues.find((l) => l.id === open);
  if (!league) return fallback;
  const saving = setTeam.variables?.leagueId === league.id;
  return (
    <LeaguePanel
      key={league.id}
      league={league}
      {...shared}
      savingTeamId={saving && setTeam.isPending ? setTeam.variables!.teamId : null}
      saveFailed={saving && setTeam.isError}
      onSaveTeam={(teamId) => void onSaveTeam(league.id, teamId)}
      refreshing={refresh.refreshingId === league.id}
      refreshBusy={refresh.busy}
      onRefresh={() => refresh.refreshLeague(league.id)}
    />
  );
}
