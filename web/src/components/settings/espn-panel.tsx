"use client";

import { ConfirmDialog } from "@/components/ui/menu";
import { useToast } from "@/components/ui/toast";
import { useDisconnectEspn } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { espnConnectPath } from "@/lib/espn";
import type { EspnState } from "@/lib/settings";

import { ESPN_STATUS } from "./connections-card";
import { PanelHead, type PanelVariant } from "./panel";
import { ActionLink, DANGER_LINK, SECONDARY, VOLT } from "./parts";

/** ESPN while we hold a login: update or reconnect the cookies, or disconnect (ADR-164). */
export function EspnPanel({
  state,
  variant,
  titleId,
  online,
  onClose,
}: {
  state: EspnState;
  variant: PanelVariant;
  titleId?: string;
  online: boolean;
  onClose?: () => void;
}) {
  const disconnect = useDisconnectEspn();
  const toast = useToast();
  const dock = variant === "dock";
  const expired = state === "expired";

  async function confirmDisconnect() {
    // Awaited: the panel goes once ESPN is disconnected.
    try {
      await disconnect.mutateAsync();
      toast("ESPN disconnected");
      onClose?.();
    } catch {
      toast("Couldn't disconnect. Try again.");
    }
  }

  const disconnectButton = (
    <ConfirmDialog
      title="Disconnect ESPN?"
      description="Leagues using this sign-in will pause."
      confirmLabel="Disconnect"
      busyLabel="Disconnecting…"
      onConfirm={confirmDisconnect}
      trigger={
        <button type="button" className={DANGER_LINK} disabled={!online}>
          Disconnect
        </button>
      }
    />
  );

  return (
    <>
      <PanelHead title="ESPN" titleId={titleId} variant={variant} onClose={onClose} action={disconnectButton} />
      <p className={cn("text-[0.8rem]", expired ? "font-bold text-warn" : "text-ink-lo")}>
        {ESPN_STATUS[state]}
        {!online && ". You're offline."}
      </p>
      <ActionLink
        href={espnConnectPath()}
        disabled={!online}
        className={cn(expired ? VOLT : SECONDARY, "h-[46px] w-full shrink-0", dock ? "mt-auto" : "mt-3")}
      >
        {expired ? "Reconnect" : "Update cookies"}
      </ActionLink>
      {!dock && <div className="mt-4 border-t border-line pt-2">{disconnectButton}</div>}
    </>
  );
}
