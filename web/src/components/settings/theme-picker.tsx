"use client";

import { useTheme } from "next-themes";
import { useRef, useSyncExternalStore } from "react";

import { arrowTarget } from "@/lib/settings";

const OPTIONS = ["system", "light", "dark"] as const;
type Option = (typeof OPTIONS)[number];

const never = () => () => {};

/** Match my device, Light or Dark (ADR-101): one radio group, moved through with the arrow keys. */
export function ThemePicker() {
  const { theme, setTheme } = useTheme();
  // The saved choice is only known in the browser, so the server render marks none.
  const hydrated = useSyncExternalStore(
    never,
    () => true,
    () => false,
  );
  const current = hydrated ? ((theme ?? "system") as Option) : null;
  const buttons = useRef<Partial<Record<Option, HTMLButtonElement | null>>>({});

  return (
    <div
      role="radiogroup"
      aria-label="Theme"
      className="flex rounded-md border border-line bg-raised p-[3px]"
      onKeyDown={(e) => {
        const next = arrowTarget(e.key, OPTIONS, current ?? "system");
        if (!next) return;
        e.preventDefault();
        setTheme(next);
        buttons.current[next]?.focus();
      }}
    >
      {OPTIONS.map((value) => (
        <button
          key={value}
          ref={(el) => {
            buttons.current[value] = el;
          }}
          type="button"
          role="radio"
          aria-checked={current === value}
          tabIndex={(current ?? "system") === value ? 0 : -1}
          onClick={() => setTheme(value)}
          className="min-h-11 flex-auto rounded-[4px] px-2 text-sm font-bold text-ink-lo aria-checked:bg-overlay aria-checked:text-ink aria-checked:shadow-card"
        >
          {value === "system" ? (
            <>
              Match <span className="sr-only">my </span>device
            </>
          ) : value === "light" ? (
            "Light"
          ) : (
            "Dark"
          )}
        </button>
      ))}
    </div>
  );
}
