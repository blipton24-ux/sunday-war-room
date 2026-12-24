"use client";

import { ChevronRight } from "lucide-react";

import { cn } from "@/lib/cn";
import { espnConnectHref, type EspnState } from "@/lib/settings";

import { ActionLink, ListCard, ROW, SECONDARY, SELECTED, TAP_ROW } from "./parts";

export const ESPN_STATUS: Record<EspnState, string> = {
  none: "Not connected",
  connected: "Connected",
  expired: "Sign-in expired",
  disconnected: "Disconnected",
};

/** ESPN has a panel only while we hold a login for it. */
export function espnOpens(state: EspnState): boolean {
  return state === "connected" || state === "expired";
}

/** One row per platform (ADR-161). Sleeper stores nothing secret, so there is nothing to open. */
export function ConnectionsCard({
  sleeper,
  espn,
  selected,
  desktop,
  online,
  onOpenEspn,
}: {
  sleeper: string | null;
  espn: EspnState;
  selected: boolean;
  desktop: boolean;
  online: boolean;
  onOpenEspn: () => void;
}) {
  return (
    <ListCard>
      <div className={ROW}>
        <span className="min-w-0 flex-1">
          <span className="block font-bold">Sleeper</span>
          {!sleeper && <span className="block text-[0.8rem] text-ink-lo">Not connected</span>}
        </span>
        {sleeper ? (
          <span className="truncate text-[0.8rem] text-ink-lo">@{sleeper}</span>
        ) : (
          <ActionLink
            href="/onboarding?platform=sleeper"
            disabled={!online}
            className={SECONDARY}
            label="Connect Sleeper"
          >
            Connect
          </ActionLink>
        )}
      </div>
      {espnOpens(espn) ? (
        <button
          type="button"
          className={cn(TAP_ROW, selected && SELECTED)}
          onClick={onOpenEspn}
          {...(desktop ? { "aria-pressed": selected } : { "aria-haspopup": "dialog" })}
        >
          <span className="min-w-0 flex-1 font-bold">ESPN</span>
          <span className={cn("text-[0.8rem]", espn === "expired" ? "font-bold text-warn" : "text-ink-lo")}>
            {ESPN_STATUS[espn]}
          </span>
          <ChevronRight aria-hidden className="size-4 shrink-0 text-ink-lo" />
        </button>
      ) : (
        <div className={ROW}>
          <span className="min-w-0 flex-1">
            <span className="block font-bold">ESPN</span>
            <span className="block text-[0.8rem] text-ink-lo">{ESPN_STATUS[espn]}</span>
          </span>
          <ActionLink href={espnConnectHref(espn)} disabled={!online} className={SECONDARY} label="Connect ESPN">
            Connect
          </ActionLink>
        </div>
      )}
    </ListCard>
  );
}
