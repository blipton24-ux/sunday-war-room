"use client";

import { FlaskConical } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/lib/api/queries";

/**
 * Shown on every signed-in screen while the owner previews the unshipped model (ADR-081): his
 * Matchup, Lineup and player screens show it; nobody else sees it. Hidden while no version is
 * in shadow (`preview_version` null), since the switch then changes nothing.
 */
export function PreviewBanner() {
  const me = useMe();
  const version = me.data?.preview_version;
  if (!me.data?.preview_model || !version) return null;
  return (
    <div
      role="status"
      className="mt-2 flex items-center gap-3 rounded-md border border-line bg-raised px-4 py-2.5 text-sm text-ink-mid"
    >
      <FlaskConical className="size-4 shrink-0" aria-hidden />
      <span className="min-w-0 flex-1">
        Previewing model {version} — only you see this. Waivers and Trades stay
        on the shipped model.
      </span>
      <Link href="/settings" className="shrink-0 font-extrabold underline">
        Turn off
      </Link>
    </div>
  );
}
