"use client";

import { KeyRound } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/lib/api/queries";
import { espnConnectPath } from "@/lib/espn";
import { espnState } from "@/lib/settings";

/**
 * Shown on every signed-in screen while the user's ESPN cookies are refused (ADR-051). Their
 * ESPN leagues stay followed but pause until they reconnect; nothing is shown from anyone else's
 * login.
 */
export function ReconnectBanner() {
  const me = useMe();
  // A deliberate disconnect is not an expiry and gets no banner (ADR-164).
  if (espnState(me.data?.platforms ?? []) !== "expired") return null;
  return (
    <div
      role="status"
      className="mt-2 flex items-center gap-3 rounded-md border border-warn/40 bg-raised px-4 text-sm text-ink"
    >
      <KeyRound className="size-4 shrink-0" aria-hidden />
      <span className="min-w-0 flex-1 py-2.5">
        Your ESPN sign-in expired, so your ESPN leagues have paused.
      </span>
      <Link href={espnConnectPath()} className="flex min-h-11 shrink-0 items-center font-extrabold underline">
        Reconnect
      </Link>
    </div>
  );
}
