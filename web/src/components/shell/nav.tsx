"use client";

import {
  ClipboardList,
  Ellipsis,
  House,
  ListOrdered,
  LogOut,
  type LucideIcon,
  RefreshCw,
  Settings,
  Swords,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { useLeague } from "@/components/league-context";
import {
  Menu,
  MenuContent,
  MenuItem,
  MenuSeparator,
  MenuTrigger,
} from "@/components/ui/menu";
import type { Schemas } from "@/lib/api/client";
import { authClient } from "@/lib/auth-client";
import { cn } from "@/lib/cn";
import { timeAgo } from "@/lib/format";

import { useRefreshAction } from "./header";
import { Logo, Wordmark } from "./logo";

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
const MORE: Tab[] = [
  { href: "/rankings", label: "Rankings", icon: ListOrdered },
  { href: "/waivers", label: "Waivers", icon: TrendingUp },
  { href: "/trades", label: "Trades", icon: Users },
  { href: "/accuracy", label: "Accuracy", icon: Target },
  { href: "/settings", label: "Settings", icon: Settings },
];

function isActive(path: string, href: string): boolean {
  return href === "/" ? path === "/" : path.startsWith(href);
}

/** A league whose ESPN sign-in expired shows SIGN IN in the switcher (P-22, ADR-115). */
function needsSignIn(l: Schemas["LeagueOut"]): boolean {
  return l.needs_reconnect;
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

/** The current time, refreshed every minute so "synced 2h ago" stays right while open. */
function useNow(): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(id);
  }, []);
  return now;
}

function SignInTag() {
  return (
    <span className="rounded-sm border-[1.5px] border-warn px-1 font-display text-[0.58rem] font-extrabold text-warn">
      SIGN IN
    </span>
  );
}

/** Phone: the More tab opens screens, the league switcher, refresh and sign out (ADR-112). */
function MoreMenu({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const { leagues, league, setLeagueId } = useLeague();
  const { refresh, busy } = useRefreshAction();

  async function signOut() {
    await authClient.signOut();
    router.replace("/sign-in");
    router.refresh();
  }

  return (
    <Menu>
      <MenuTrigger asChild>{children}</MenuTrigger>
      <MenuContent
        align="end"
        side="top"
        className="max-h-[70dvh] overflow-y-auto"
      >
        {MORE.map(({ href, label, icon: Icon }) => (
          <MenuItem
            key={href}
            active={isActive(path, href)}
            onSelect={() => router.push(href)}
          >
            <span className="flex items-center gap-2.5">
              <Icon className="size-[18px]" />
              {label}
            </span>
          </MenuItem>
        ))}
        <MenuSeparator />
        <div className="px-3 pb-1 pt-1.5 text-[0.72rem] font-bold text-ink-lo">
          League
        </div>
        {leagues.map((l) => (
          <MenuItem
            key={l.id}
            active={l.id === league?.id}
            onSelect={() => setLeagueId(l.id)}
          >
            <LeagueLabel league={l} />
            {needsSignIn(l) ? (
              <SignInTag />
            ) : (
              l.id === league?.id && <span aria-hidden>✓</span>
            )}
          </MenuItem>
        ))}
        <MenuItem onSelect={() => router.push("/onboarding")}>
          + Connect a league
        </MenuItem>
        <MenuSeparator />
        <MenuItem disabled={busy} onSelect={refresh}>
          <span className="flex items-center gap-2.5">
            <RefreshCw className={cn("size-[18px]", busy && "animate-spin")} />
            {busy ? "Syncing…" : "Refresh league"}
          </span>
        </MenuItem>
        <MenuItem onSelect={signOut}>
          <span className="flex items-center gap-2.5">
            <LogOut className="size-[18px]" />
            Sign out
          </span>
        </MenuItem>
      </MenuContent>
    </Menu>
  );
}

/** Phone: bottom tab bar, thumb-reachable. Active tab: ink icon on a Volt pill. */
export function BottomNav() {
  const path = usePathname();
  const moreOn = MORE.some((t) => isActive(path, t.href));
  const item = (on: boolean) =>
    cn(
      "flex min-h-14 flex-col items-center gap-1 pb-1.5 text-[0.7rem] font-semibold text-ink-lo",
      on && "text-ink [&_.pill]:bg-brand [&_.pill]:text-on-brand",
    );
  return (
    <nav
      className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-raised pb-[env(safe-area-inset-bottom)] lg:hidden"
      aria-label="Main"
    >
      <div className="grid grid-cols-4 px-1 pt-1.5">
        {MAIN.map(({ href, label, icon: Icon }) => {
          const on = isActive(path, href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={on ? "page" : undefined}
              className={item(on)}
            >
              <span className="pill grid h-7 w-12 place-items-center rounded-full">
                <Icon className="size-[18px]" />
              </span>
              {label}
            </Link>
          );
        })}
        <MoreMenu>
          <button className={item(moreOn)}>
            <span className="pill grid h-7 w-12 place-items-center rounded-full">
              <Ellipsis className="size-[18px]" />
            </span>
            More
          </button>
        </MoreMenu>
      </div>
    </nav>
  );
}

/** Desktop (lg and up): sidebar with the logo, every screen and the league (ADR-104, ADR-112). */
export function Sidebar() {
  const path = usePathname();
  const router = useRouter();
  const { leagues, league, setLeagueId } = useLeague();
  const { refresh, busy } = useRefreshAction();

  async function signOut() {
    await authClient.signOut();
    router.replace("/sign-in");
    router.refresh();
  }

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
        {[...MAIN, ...MORE].filter((t) => t.href !== "/settings").map(({ href, label, icon: Icon }) => {
          const on = isActive(path, href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={on ? "page" : undefined}
              className={link(on)}
            >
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
            isActive(path, "/settings") && "bg-overlay",
          )}
        >
          {league ? (
            <LeagueLabel league={league} />
          ) : (
            <b className="min-w-0 flex-1 text-sm">No league</b>
          )}
          {league && needsSignIn(league) && <SignInTag />}
          <Settings aria-hidden className="size-4 shrink-0 text-ink-lo" />
        </MenuTrigger>
        <MenuContent side="top">
          {leagues.map((l) => (
            <MenuItem
              key={l.id}
              active={l.id === league?.id}
              onSelect={() => setLeagueId(l.id)}
            >
              <LeagueLabel league={l} />
            {needsSignIn(l) ? (
              <SignInTag />
            ) : (
              l.id === league?.id && <span aria-hidden>✓</span>
            )}
            </MenuItem>
          ))}
          <MenuItem onSelect={() => router.push("/onboarding")}>
            + Connect a league
          </MenuItem>
          <MenuSeparator />
          <MenuItem onSelect={() => router.push("/settings")}>
            <span className="flex items-center gap-2.5">
              <Settings className="size-[18px]" />
              Settings
            </span>
          </MenuItem>
          <MenuItem disabled={busy} onSelect={refresh}>
            <span className="flex items-center gap-2.5">
              <RefreshCw className={cn("size-[18px]", busy && "animate-spin")} />
              {busy ? "Syncing…" : "Refresh league"}
            </span>
          </MenuItem>
          <MenuItem onSelect={signOut}>
          <span className="flex items-center gap-2.5">
            <LogOut className="size-[18px]" />
            Sign out
          </span>
        </MenuItem>
        </MenuContent>
      </Menu>
    </aside>
  );
}
