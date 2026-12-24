/** The Settings page's own building blocks (mockups/p6-settings-r3.html): plain rows in one card. */
import Link from "next/link";

import { Skeleton } from "@/components/ui/primitives";
import { cn } from "@/lib/cn";

// DESIGN.md's buttons: secondary is surface with a 1.5 px line border, primary is the Volt fill.
const BUTTON =
  "inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-md disabled:cursor-not-allowed disabled:bg-overlay disabled:text-ink-lo";
export const SECONDARY = cn(
  BUTTON,
  "min-h-11 border-[1.5px] border-line bg-raised px-4 text-sm font-semibold text-ink hover:bg-overlay",
);
export const VOLT = cn(BUTTON, "min-h-[46px] bg-brand px-4 font-extrabold text-on-brand hover:brightness-105");
export const DANGER_LINK =
  "min-h-11 min-w-11 shrink-0 rounded-md px-1 text-sm font-bold text-bad disabled:cursor-not-allowed disabled:text-ink-lo";

export const ROW = "flex min-h-[58px] w-full items-center gap-3 px-3 py-2 text-left";
/** A row that is itself the control. The focus ring sits inside the card, which clips. */
export const TAP_ROW = cn(
  ROW,
  "transition-colors hover:bg-overlay focus-visible:-outline-offset-2 disabled:cursor-not-allowed disabled:text-ink-lo",
);
export const SELECTED = "bg-overlay shadow-[inset_3px_0_0_var(--ink-hi)]";

export function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="eyebrow">{title}</h2>
      {children}
    </section>
  );
}

export function ListCard({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("divide-y divide-line overflow-hidden rounded-[10px] bg-raised shadow-card", className)}
      {...props}
    />
  );
}

/** A load that failed says so and offers the way back, never an empty list (ADR-099). */
export function LoadError({ what, onRetry }: { what: string; onRetry: () => void }) {
  return (
    <div role="alert" className={ROW}>
      <span className="min-w-0 flex-1 text-sm font-bold text-bad">Couldn&apos;t load {what}.</span>
      <button type="button" className={SECONDARY} onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

export function LoadingRows({ label, rows }: { label: string; rows: number }) {
  return (
    <ListCard role="status" aria-busy="true" aria-label={label}>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className={ROW}>
          <span className="flex flex-1 flex-col gap-2.5">
            <Skeleton className="h-3 w-1/2 rounded bg-high" />
            <Skeleton className="h-3 w-1/3 rounded bg-high" />
          </span>
          <Skeleton className="h-3 w-14 rounded bg-high" />
        </div>
      ))}
    </ListCard>
  );
}

/** A link that looks like a button; offline it is a disabled button instead. */
export function ActionLink({
  href,
  disabled,
  className,
  children,
  label,
}: {
  href: string;
  disabled: boolean;
  className: string;
  children: React.ReactNode;
  /** When the visible word needs more to make sense on its own. */
  label?: string;
}) {
  return disabled ? (
    <button type="button" disabled className={className} aria-label={label}>
      {children}
    </button>
  ) : (
    <Link href={href} className={className} aria-label={label}>
      {children}
    </Link>
  );
}
