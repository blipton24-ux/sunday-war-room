"use client";

import { WifiOff } from "lucide-react";

import { useOnline } from "@/lib/use-online";

/**
 * Shown while the phone has no connection (ADR-100, ADR-115): the screens keep the data they
 * already loaded, so this only says why nothing updates.
 */
export function OfflineBanner() {
  if (useOnline()) return null;
  return (
    <div
      role="status"
      className="mt-2 flex items-center gap-3 rounded-md border border-line bg-raised px-4 py-2.5 text-sm text-ink-mid"
    >
      <WifiOff className="size-4 shrink-0" aria-hidden />
      <span className="min-w-0 flex-1">
        You&apos;re offline. Showing what was last loaded.
      </span>
    </div>
  );
}
