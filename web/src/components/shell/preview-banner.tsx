"use client";

import { FlaskConical } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/lib/api/queries";

/**
 * Shown on every signed-in screen while the owner previews the unshipped model (ADR-081): his
 * Matchup, Lineup and player screens show model 2.0.0; nobody else sees it.
 */
export function PreviewBanner() {
  const me = useMe();
  if (!me.data?.preview_model) return null;
  return (
    <div
      role="status"
      className="mx-auto mt-2 flex max-w-5xl items-center gap-3 rounded-[14px] bg-sea/15 px-4 py-2.5 text-sm text-sea"
    >
      <FlaskConical className="size-4 shrink-0" aria-hidden />
      <span className="min-w-0 flex-1">
        Previewing model 2.0.0 — only you see this. Waivers and Trades still use
        1.0.0.
      </span>
      <Link href="/settings" className="shrink-0 font-extrabold underline">
        Turn off
      </Link>
    </div>
  );
}
