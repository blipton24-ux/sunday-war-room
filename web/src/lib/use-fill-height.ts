"use client";

import { type RefObject, useEffect, useState } from "react";

/**
 * The height that makes `ref` end `gap` px above the bottom of the window, measured from where it
 * starts, so its columns can scroll on their own (Matchup on desktop). Undefined while `enabled`
 * is false. Re-measured when the window or anything above it changes size.
 */
export function useFillHeight(ref: RefObject<HTMLElement | null>, enabled: boolean, gap = 16): number | undefined {
  const [height, setHeight] = useState<number>();
  useEffect(() => {
    const el = ref.current;
    if (!enabled || !el) return;
    const measure = () =>
      setHeight(Math.max(240, Math.floor(window.innerHeight - el.getBoundingClientRect().top - gap)));
    measure();
    window.addEventListener("resize", measure);
    const ro = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    const header = document.querySelector("header");
    if (header) ro?.observe(header);
    return () => {
      window.removeEventListener("resize", measure);
      ro?.disconnect();
    };
  }, [ref, enabled, gap]);
  return enabled ? height : undefined;
}
