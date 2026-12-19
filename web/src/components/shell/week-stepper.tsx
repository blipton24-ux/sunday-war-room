"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";

import { useLeague } from "@/components/league-context";
import { cn } from "@/lib/cn";

/**
 * Previous / this week / next week, beside each page title (ADR-112). Each arrow is a 44 px
 * touch target; tapping the week returns to the league's current week.
 */
export function WeekStepper() {
  const { week, setWeek, league } = useLeague();
  if (week == null) return null;
  const current = league?.current_week;
  const step =
    "grid size-11 shrink-0 place-items-center text-ink-lo hover:text-ink disabled:opacity-30";
  return (
    <div className="flex shrink-0 items-center">
      <button
        aria-label="Previous week"
        disabled={week <= 1}
        onClick={() => setWeek(week - 1)}
        className={step}
      >
        <ChevronLeft className="size-[18px]" />
      </button>
      <button
        onClick={() => current && setWeek(current)}
        title={
          current && week !== current ? `Back to week ${current}` : undefined
        }
        className={cn(
          "nums min-h-11 font-display text-[0.95rem] font-extrabold",
          current &&
            week !== current &&
            "text-accent underline underline-offset-4",
        )}
      >
        Week {week}
      </button>
      <button
        aria-label="Next week"
        disabled={week >= 18}
        onClick={() => setWeek(week + 1)}
        className={step}
      >
        <ChevronRight className="size-[18px]" />
      </button>
    </div>
  );
}
