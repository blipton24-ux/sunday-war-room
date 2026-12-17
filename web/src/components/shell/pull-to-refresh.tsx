"use client";

import { useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useEffect, useRef, useState } from "react";

const TRIGGER = 70; // px of pull that reloads

/**
 * Pull down at the top of a screen to reload its data (P6 task T1). An installed app has no
 * browser reload button, so this is the phone's way to ask for fresh scores. It re-reads what
 * the API already has; the league sync itself stays in the More menu.
 */
export function PullToRefresh() {
  const qc = useQueryClient();
  const [pull, setPull] = useState(0);
  const [busy, setBusy] = useState(false);
  const start = useRef<number | null>(null);
  const distance = useRef(0);

  useEffect(() => {
    const down = (e: TouchEvent) => {
      // Not from inside a menu, dialog or sideways-scrolling row: those drags scroll that thing.
      const inside = (e.target as Element | null)?.closest?.(
        '[role="menu"], [role="dialog"], [role="alertdialog"], .overflow-x-auto, .snap-x',
      );
      start.current =
        !inside && window.scrollY <= 0 && e.touches.length === 1 ? e.touches[0]!.clientY : null;
    };
    const move = (e: TouchEvent) => {
      if (start.current == null) return;
      distance.current = Math.max(0, Math.min(110, (e.touches[0]!.clientY - start.current) * 0.5));
      setPull(distance.current);
    };
    const up = () => {
      if (start.current == null) return;
      start.current = null;
      const pulled = distance.current;
      distance.current = 0;
      setPull(0);
      if (pulled >= TRIGGER) {
        setBusy(true);
        void qc.refetchQueries({ type: "active" }).finally(() => setBusy(false));
      }
    };
    window.addEventListener("touchstart", down, { passive: true });
    window.addEventListener("touchmove", move, { passive: true });
    window.addEventListener("touchend", up);
    return () => {
      window.removeEventListener("touchstart", down);
      window.removeEventListener("touchmove", move);
      window.removeEventListener("touchend", up);
    };
  }, [qc]);

  if (pull === 0 && !busy) return null;
  return (
    <div
      role="status"
      aria-label={busy ? "Reloading" : pull >= TRIGGER ? "Release to reload" : "Pull to reload"}
      className="pointer-events-none fixed inset-x-0 z-50 flex justify-center lg:hidden"
      style={{ top: `calc(env(safe-area-inset-top) + ${busy ? 64 : 24 + pull / 2}px)` }}
    >
      <span className="grid size-9 place-items-center rounded-full border border-line bg-raised text-ink">
        <RefreshCw
          className={busy ? "size-4 animate-spin" : "size-4"}
          style={busy ? undefined : { transform: `rotate(${pull * 3}deg)`, opacity: Math.min(1, pull / TRIGGER) }}
        />
      </span>
    </div>
  );
}
