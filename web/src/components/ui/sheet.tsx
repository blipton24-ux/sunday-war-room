"use client";

/**
 * A phone sheet that slides up over the screen (ADR-098): scrim, Escape, swipe down on the top
 * strip, focus moved in and given back, and the page behind held still. Used by the player sheet
 * and by Settings.
 */
import { useEffect, useRef, useState } from "react";

import { cn } from "@/lib/cn";
import { tabTarget } from "@/lib/focus";

const FOCUSABLE = "a[href], button:not(:disabled), select:not(:disabled), input:not(:disabled), summary";

export function BottomSheet({
  onClose,
  label,
  labelledBy,
  className,
  trapFocus = false,
  closeHandle = false,
  children,
}: {
  /** Keep it stable (useCallback): a new one runs the focus effect again. */
  onClose: () => void;
  label?: string;
  labelledBy?: string;
  /** Height and padding of the sheet itself. */
  className?: string;
  /** Keep Tab inside the sheet. */
  trapFocus?: boolean;
  /** Make the grab handle a Close button, for a sheet that has no other one. */
  closeHandle?: boolean;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [drag, setDrag] = useState<{ start: number; dy: number } | null>(null);
  // Once touched, the entrance animation stays off: removing the inline `animation: none` at the
  // end of a drag would restart it and the sheet would slide up from the bottom again.
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    const back = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      // A dialog on top of the sheet takes its own Escape first.
      if (e.key === "Escape" && !e.defaultPrevented) onClose();
      const sheet = ref.current;
      if (!trapFocus || e.key !== "Tab" || !sheet) return;
      const active = document.activeElement;
      // A dialog on top (a confirm box) is outside the sheet and traps its own focus.
      if (active !== document.body && !sheet.contains(active)) return;
      const items = [...sheet.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((x) => !x.closest("[inert]"));
      const next = tabTarget(items, active, sheet, e.shiftKey);
      if (next) {
        e.preventDefault();
        next.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
      back?.focus();
    };
  }, [onClose, trapFocus]);

  return (
    <div className="fixed inset-0 z-50">
      <div className="animate-fade-in absolute inset-0 bg-scrim" onClick={onClose} aria-hidden />
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-label={label}
        aria-labelledby={labelledBy}
        tabIndex={-1}
        className={cn(
          "animate-sheet-up absolute inset-x-0 bottom-0 overflow-y-auto overscroll-contain rounded-t-[16px] bg-raised px-4 pb-8 pt-[25px] shadow-[var(--pop)] outline-none",
          className,
        )}
        style={{
          ...(touched && { animation: "none", transition: drag ? "none" : "transform 200ms ease-out" }),
          ...(drag && { transform: `translateY(${Math.max(0, drag.dy)}px)` }),
        }}
      >
        {/* Swipe down on the top strip to close (ADR-098). 44px tall so a thumb finds it. */}
        <div
          className="absolute inset-x-0 top-0 z-10 h-11 touch-none"
          onPointerDown={(e) => {
            setTouched(true);
            setDrag({ start: e.clientY, dy: 0 });
          }}
          onPointerMove={(e) => drag && setDrag({ ...drag, dy: e.clientY - drag.start })}
          onPointerUp={() => {
            if (drag && drag.dy > 90) onClose();
            setDrag(null);
          }}
          onPointerCancel={() => setDrag(null)}
        >
          {closeHandle ? (
            // A press that ends where it began is a click; a swipe is handled above.
            <button type="button" aria-label="Close" onClick={onClose} className="mx-auto flex h-11 w-16 items-start justify-center rounded-md pt-2">
              <span className="h-[5px] w-[38px] rounded-full bg-line" aria-hidden />
            </button>
          ) : (
            <div className="mx-auto mt-2 h-[5px] w-[38px] rounded-full bg-line" aria-hidden />
          )}
        </div>
        {children}
      </div>
    </div>
  );
}
