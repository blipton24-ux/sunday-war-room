"use client";

import { ClipboardList, Ellipsis, House, KeyRound, type LucideIcon, RefreshCw, Settings, Swords } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useState } from "react";

import { useLeague } from "@/components/league-context";
import { Menu, MenuContent, MenuItem, MenuSeparator, MenuTrigger } from "@/components/ui/menu";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { timeAgo } from "@/lib/format";
import { signInNeededElsewhere } from "@/lib/leagues-recent";
import { pauseAction, pauseReason } from "@/lib/settings";
import { isScreen, selectedTab } from "@/lib/tab-bar";
import { useGoFromMore } from "@/lib/use-go-from-more";
import { useNow } from "@/lib/use-now";

import { Logo, Wordmark } from "./logo";
import { MORE_SCREENS, MoreSheet } from "./more-sheet";
import { useRefreshAction } from "./refresh";

interface Tab {
  href: string;
  label: string;
  icon: LucideIcon;
}

// ADR-097: four phone tabs, Chat hidden until P5; the rest lives under More.
const MAIN: Tab[] = [
  { href: "/", label: "Home", icon: House },
  { href: "/lineup", label: "Lineup", icon: ClipboardList },
  { href: "/matchup", label: "Matchup", icon: Swords },
];

/** An expired ESPN sign-in shows SIGN IN in the switcher (P-22, ADR-115); a disconnect doesn't (ADR-164). */
function needsSignIn(l: Schemas["LeagueOut"]): boolean {
  return pauseReason(l) === "expired";
}

/**
 * A league's name with when it last synced (ADR-115): a green dot when fresh, amber once it is
 * over 2 hours old or never synced, "syncing…" while a sync runs.
 */
function LeagueLabel({ league }: { league: Schemas["LeagueOut"] }) {
  const syncing = league.sync_status === "queued" || league.sync_status === "running";
  const now = useNow();
  const age = league.last_synced_at ? now.getTime() - new Date(league.last_synced_at).getTime() : Infinity;
  const old = age > 2 * 3600_000;
  return (
    <span className="min-w-0 flex-1 leading-tight">
      <span className="block truncate">{league.name}</span>
      <small className="flex items-center gap-1.5 text-[0.72rem] font-normal text-ink-lo">
        <i
          aria-hidden
          className={cn("size-1.5 shrink-0 rounded-full", syncing ? "bg-ink-lo" : old ? "bg-warn" : "bg-good")}
        />
        {syncing ? "syncing…" : `synced ${timeAgo(league.last_synced_at, now)}`}
      </small>
    </span>
  );
}

function SignInTag() {
  return (
    <span className="rounded-sm border-[1.5px] border-warn px-1 font-display text-[0.58rem] font-extrabold text-warn">
      SIGN IN
    </span>
  );
}

/**
 * Phone: a glass pill of tabs floating over the screen (ADR-172, mockups/p5-tab-bar.html, A).
 * Volt sits behind the whole selected tab and slides to the next one.
 */
export function BottomNav() {
  const path = usePathname();
  const { leagues } = useLeague();
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const { going, go, forget } = useGoFromMore();
  const selected = selectedTab(
    path,
    MAIN.map((t) => t.href),
    MORE_SCREENS.map((t) => t.href),
    open || going,
  );
  const moreOn = selected === MAIN.length;
  const count = MAIN.length + 1;
  const signIn = signInNeededElsewhere(leagues, null);
  const TAB =
    "group relative flex min-h-[54px] min-w-0 flex-col items-center justify-center gap-[2px] whitespace-nowrap rounded-[27px] text-[0.7rem] font-bold leading-[1.2] text-ink-mid focus-visible:-outline-offset-2 focus-visible:outline-ink data-on:text-on-brand data-on:focus-visible:outline-on-brand @max-[12rem]:rounded-[14px] @max-[12rem]:py-[4px] @max-[12rem]:data-on:bg-brand @max-[12rem]:data-on:shadow-[inset_0_0_0_1px_var(--accent)] motion-safe:transition-colors motion-safe:delay-[90ms] motion-safe:duration-[130ms] motion-safe:ease-linear";
  const ICON =
    "size-[22px] motion-safe:transition-transform motion-safe:duration-[120ms] motion-safe:group-active:scale-[.86]";
  return (
    <>
      {/* The row lets taps through beside the pill; a round button can join it on the right. */}
      <div className="pointer-events-none fixed inset-x-[8px] bottom-[var(--dock-bottom)] z-40 flex justify-center @container lg:hidden">
        <nav
          aria-label="Main"
          className="glass pointer-events-auto min-h-[62px] w-full max-w-[19rem] rounded-[31px] p-[4px] @max-[12rem]:rounded-[22px]"
        >
          <div className="relative grid auto-cols-fr grid-flow-col @max-[12rem]:auto-cols-auto">
            <span
              aria-hidden
              className="tab-mark pointer-events-none @max-[12rem]:hidden absolute inset-y-0 left-0 rounded-[27px] bg-brand shadow-[inset_0_0_0_1px_var(--accent)] ease-[cubic-bezier(0.65,0,0.35,1)] motion-safe:transition-[translate,opacity] motion-safe:duration-[260ms]"
              style={{
                width: `${100 / count}%`,
                translate: `${Math.max(0, selected) * 100}%`,
                opacity: selected < 0 ? 0 : 1,
              }}
            />
            {MAIN.map(({ href, label, icon: Icon }, i) => (
              <Link
                key={href}
                href={href}
                aria-current={isScreen(path, href) ? "page" : undefined}
                data-on={selected === i || undefined}
                className={TAB}
              >
                <Icon aria-hidden className={ICON} />
                {label}
              </Link>
            ))}
            <button
              type="button"
              aria-haspopup="dialog"
              aria-expanded={open}
              data-on={moreOn || undefined}
              onClick={(e) => {
                e.currentTarget.focus(); // Safari doesn't focus on tap; the sheet returns focus here
                forget();
                setOpen((o) => !o);
              }}
              className={TAB}
            >
              {signIn && (
                <span aria-hidden className="absolute left-1/2 top-0.5 ml-2">
                  <span className="rounded-sm border-[1.5px] border-warn bg-raised px-1 font-display text-[0.7rem] font-extrabold text-warn">
                    !
                  </span>
                </span>
              )}
              <Ellipsis aria-hidden className={ICON} />
              More
              {signIn && <span className="sr-only">, sign-in needed</span>}
            </button>
          </div>
        </nav>
      </div>
      <div className="lg:hidden">
        <MoreSheet open={open} onClose={close} onNavigate={go} />
      </div>
    </>
  );
}

/** Desktop (lg and up): sidebar with the logo, every screen and the league (ADR-104, ADR-112). */
export function Sidebar() {
  const path = usePathname();
  const router = useRouter();
  const { leagues, league, setLeagueId } = useLeague();
  const { refresh, busy } = useRefreshAction();
  const paused = league && pauseAction(league);

  const link = (on: boolean) =>
    cn(
      "flex min-h-10 items-center gap-2.5 rounded-md px-3 text-sm font-semibold text-ink-mid hover:bg-overlay hover:text-ink",
      on && "bg-brand text-on-brand hover:bg-brand hover:text-on-brand",
    );

  return (
    <aside className="sticky top-0 hidden h-dvh w-60 shrink-0 flex-col gap-1 border-r border-line bg-raised p-3 lg:flex">
      <Link href="/" className="mb-3 flex items-center gap-2.5 px-2 py-1.5">
        <Logo size={30} />
        <Wordmark />
      </Link>
      <nav aria-label="Main" className="flex flex-col gap-0.5">
        {/* ADR-117: on desktop, Settings lives in the league menu, like an account menu. */}
        {[...MAIN, ...MORE_SCREENS]
          .filter((t) => t.href !== "/settings")
          .map(({ href, label, icon: Icon }) => {
            const on = isScreen(path, href);
            return (
              <Link key={href} href={href} aria-current={on ? "page" : undefined} className={link(on)}>
                <Icon className="size-[18px]" />
                {label}
              </Link>
            );
          })}
      </nav>
      <span className="flex-1" />
      <Menu>
        <MenuTrigger
          className={cn(
            "flex min-h-12 w-full items-center gap-2 rounded-md border border-line px-3 text-left hover:bg-overlay",
            isScreen(path, "/settings") && "bg-overlay",
          )}
        >
          {league ? <LeagueLabel league={league} /> : <b className="min-w-0 flex-1 text-sm">No league</b>}
          {league && needsSignIn(league) && <SignInTag />}
          <Settings aria-hidden className="size-4 shrink-0 text-ink-lo" />
        </MenuTrigger>
        <MenuContent side="top">
          {leagues.map((l) => (
            <MenuItem key={l.id} active={l.id === league?.id} onSelect={() => setLeagueId(l.id)}>
              <LeagueLabel league={l} />
              {needsSignIn(l) ? <SignInTag /> : l.id === league?.id && <span aria-hidden>✓</span>}
            </MenuItem>
          ))}
          <MenuItem onSelect={() => router.push("/onboarding")}>+ Connect a league</MenuItem>
          <MenuSeparator />
          <MenuItem onSelect={() => router.push("/settings")}>
            <span className="flex items-center gap-2.5">
              <Settings className="size-[18px]" />
              Settings
            </span>
          </MenuItem>
          {paused ? (
            <MenuItem onSelect={() => router.push(paused.href)}>
              <span className="flex items-center gap-2.5">
                <KeyRound className="size-[18px]" />
                {paused.label} ESPN
              </span>
            </MenuItem>
          ) : (
            <MenuItem disabled={busy} onSelect={refresh}>
              <span className="flex items-center gap-2.5">
                <RefreshCw className={cn("size-[18px]", busy && "animate-spin")} />
                {busy ? "Syncing…" : "Refresh league"}
              </span>
            </MenuItem>
          )}
        </MenuContent>
      </Menu>
    </aside>
  );
}
