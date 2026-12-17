/**
 * Small building blocks from the No Huddle mockup (v3): cards separate from the page
 * by surface level, never by borders; chips; skeletons; empty and error states.
 */
import type { LucideIcon } from "lucide-react";

import { cn } from "@/lib/cn";

export function Card({
  className,
  glow,
  ...props
}: React.HTMLAttributes<HTMLDivElement> & { glow?: boolean }) {
  return (
    <div
      className={cn("rounded-[10px] bg-raised p-4 shadow-card", glow && "accent-ring", className)}
      {...props}
    />
  );
}

export function Section({
  title,
  className,
  children,
}: {
  title?: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <section className={className}>
      {title && <h3 className="eyebrow">{title}</h3>}
      {children}
    </section>
  );
}

type ChipTone = "dim" | "live" | "final" | "accent" | "neutral" | "good" | "warn" | "bad";

// DESIGN.md tags: status words in a 1.5 px border of their color, never a tinted fill (tints
// pull small colored text under 4.5:1 in the light theme). LIVE is a static Volt tag.
const CHIP: Record<ChipTone, string> = {
  dim: "border-line text-ink-mid",
  live: "border-brand bg-brand text-on-brand",
  final: "border-line text-ink-lo",
  accent: "border-current text-accent",
  neutral: "border-line text-ink-mid",
  good: "border-current text-good",
  warn: "border-current text-warn",
  bad: "border-current text-bad",
};

export function Chip({
  tone = "dim",
  className,
  children,
}: {
  tone?: ChipTone;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border-[1.5px] px-1.5 py-px text-[0.66rem] font-bold",
        CHIP[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-[10px] bg-raised", className)} />;
}

export function ScreenSkeleton() {
  return (
    <div className="flex flex-col gap-4" aria-busy="true" aria-label="Loading">
      <Skeleton className="h-8 w-40" />
      <Skeleton className="h-44" />
      <Skeleton className="h-24" />
      <Skeleton className="h-16" />
      <Skeleton className="h-16" />
    </div>
  );
}

export function EmptyState({
  icon: Icon,
  title,
  children,
  action,
}: {
  icon: LucideIcon;
  title: string;
  children?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="px-5 py-12 text-center text-ink-lo">
      <div className="accent-soft mx-auto mb-3 grid size-14 place-items-center rounded-full text-accent">
        <Icon className="size-6" aria-hidden />
      </div>
      <h3 className="mb-1.5 font-display text-lg font-extrabold text-ink">
        {title}
      </h3>
      {children && <div className="mx-auto max-w-sm text-sm">{children}</div>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="text-center">
      <p className="font-semibold text-bad">{title}</p>
      {message && <p className="mt-1 text-sm text-ink-lo">{message}</p>}
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-3 min-h-11 rounded-md border-[1.5px] border-line bg-raised px-4 text-sm font-semibold text-ink hover:bg-overlay"
        >
          Try again
        </button>
      )}
    </Card>
  );
}

/**
 * A refresh failed but the screen still has data (ADR-099, ADR-115): keep the data, say what
 * failed and how old it is, and offer Retry.
 */
export function StaleBanner({ asOf, onRetry }: { asOf: Date | null; onRetry: () => void }) {
  const time = asOf?.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }).toLowerCase();
  return (
    <div
      role="alert"
      className="flex items-center gap-3 rounded-md border border-bad/50 bg-raised px-4 py-2.5 text-sm"
    >
      <span className="min-w-0 flex-1">
        <b className="text-bad">Couldn&apos;t update.</b>{" "}
        {time && <span className="text-ink-mid">As of {time}.</span>}
      </span>
      <button onClick={onRetry} className="min-h-11 shrink-0 px-1 font-bold text-accent underline">
        Retry
      </button>
    </div>
  );
}

export function PrimaryButton({
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex min-h-11 w-full items-center justify-center gap-2 rounded-md bg-brand px-4 py-3 font-extrabold text-on-brand hover:brightness-105 disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}

export function SecondaryButton({
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex min-h-11 items-center justify-center gap-2 rounded-md bg-high px-4 py-2.5 text-sm font-semibold text-ink-mid hover:text-ink disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
