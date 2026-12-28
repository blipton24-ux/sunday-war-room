"use client";

/**
 * The phone's More sheet (mockups/p6-more-r2.html, "Opens in place"): the current league with
 * Refresh, four screens, Settings and Connect a league. Tapping the league opens the picker above
 * it without moving the screens; picking closes only the picker. A long list slides up over the
 * sheet, and Escape or Back steps out one level at a time.
 */
import {
  Check,
  ChevronLeft,
  ChevronUp,
  KeyRound,
  ListOrdered,
  type LucideIcon,
  Plus,
  RefreshCw,
  Settings,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { useLeague } from "@/components/league-context";
import { useIsDesktop } from "@/components/player/player-sheet";
import { BottomSheet } from "@/components/ui/sheet";
import type { Schemas } from "@/lib/api/client";
import { useLeagues } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { initials } from "@/lib/format";
import {
  SEARCH_OVER,
  headState,
  pickerFor,
  rowState,
  searchLeagues,
  signInNeededElsewhere,
} from "@/lib/leagues-recent";
import { loadState } from "@/lib/settings";
import { useNow } from "@/lib/use-now";
import { useOnline } from "@/lib/use-online";

import { useRefreshAction } from "./refresh";

type League = Schemas["LeagueOut"];

interface Screen {
  href: string;
  label: string;
  icon: LucideIcon;
}

/** The screens that have no tab of their own (ADR-097). */
export const MORE_SCREENS: Screen[] = [
  { href: "/rankings", label: "Rankings", icon: ListOrdered },
  { href: "/waivers", label: "Waivers", icon: TrendingUp },
  { href: "/trades", label: "Trades", icon: Users },
  { href: "/accuracy", label: "Accuracy", icon: Target },
  { href: "/settings", label: "Settings", icon: Settings },
];

const EASE_OUT = "cubic-bezier(0.16, 1, 0.3, 1)";
const PRESS = "transition-colors duration-100 active:bg-high"; // pressed is darker; only the tab bar's icons shrink (DESIGN.md)
const CARD = "rounded-lg bg-raised shadow-[0_0_0_1px_var(--line)]";

/** Every scripted movement goes through here, so reduced motion turns them all off. */
function ms(duration: number): number {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : duration;
}

function slide(el: Element, from: string, to: string, duration: number): Animation {
  const animation = el.animate([{ transform: from }, { transform: to }], {
    duration: ms(duration),
    easing: EASE_OUT,
    fill: "both",
  });
  // Once it has arrived, let go: a held "none" would override the swipe's own transform.
  if (to === "none") animation.finished.then(() => animation.cancel()).catch(() => {});
  return animation;
}

/**
 * Keeps a mark over the chosen item of `box` and slides it when the choice changes. The first
 * placement, or one after nothing was chosen, appears without sliding.
 */
function useSlidingMark(target: string) {
  const box = useRef<HTMLDivElement>(null);
  const mark = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const el = mark.current;
    const at = box.current?.querySelector<HTMLElement>(target);
    if (!el) return;
    const placed = el.style.display === "block";
    el.style.display = at ? "block" : "none";
    if (!at) return;
    if (!placed) el.style.transition = "none";
    el.style.transform = `translate(${at.offsetLeft}px, ${at.offsetTop}px)`;
    el.style.height = `${at.offsetHeight}px`;
    if (!placed) {
      void el.offsetWidth;
      el.style.transition = "";
    }
  });
  return { box, mark };
}

const MARK = "pointer-events-none absolute left-0 top-0 hidden duration-200 ease-[cubic-bezier(0.16,1,0.3,1)]";

function Tile({ name, small }: { name: string; small?: boolean }) {
  return (
    <span
      aria-hidden
      className={cn(
        "grid shrink-0 place-items-center bg-overlay font-display text-[0.78rem] font-extrabold text-ink-mid shadow-[inset_0_0_0_1px_var(--line)]",
        small ? "size-[34px] rounded-[8px]" : "size-10 rounded-[10px]",
      )}
    >
      {initials(name)}
    </span>
  );
}

function Tag({ children }: { children: React.ReactNode }) {
  return (
    <span className="shrink-0 whitespace-nowrap rounded-sm border-[1.5px] border-warn px-1 font-display text-[0.7rem] font-extrabold text-warn">
      {children}
    </span>
  );
}

function LeagueRows({
  leagues,
  currentId,
  now,
  onPick,
  label,
  className,
  children,
}: {
  leagues: League[];
  currentId: number | null;
  now: Date;
  onPick: (id: number) => void;
  label: string;
  className?: string;
  /** Rows above the leagues. */
  children?: React.ReactNode;
}) {
  const { box, mark } = useSlidingMark('[aria-current="true"]');
  return (
    <div ref={box} role="group" aria-label={label} className={cn(CARD, "relative mx-px overflow-hidden")}>
      <span
        ref={mark}
        aria-hidden
        className={cn(MARK, "w-full bg-overlay shadow-[inset_3px_0_0_var(--ink-hi)] transition-transform")}
      />
      {children}
      {leagues.map((l) => {
        const { line, tag } = rowState(l, now);
        const current = l.id === currentId;
        return (
          <button
            key={l.id}
            type="button"
            aria-current={current ? "true" : undefined}
            onClick={() => onPick(l.id)}
            className={cn(
              PRESS,
              "relative flex w-full items-center gap-2.5 border-t border-line px-3 text-left first-of-type:border-t-0",
              className,
            )}
          >
            <Tile name={l.name} small />
            <span className="min-w-0 flex-1 leading-tight">
              <b className="block truncate text-[0.95rem]">{l.name}</b>
              <small className="block text-[0.78rem] text-ink-lo">{line}</small>
            </span>
            {tag ? <Tag>{tag}</Tag> : current && <Check aria-hidden className="size-5 text-accent" />}
          </button>
        );
      })}
    </div>
  );
}

/** The 3px bar under the league card while its sync runs. */
function SyncBar({ on }: { on: boolean }) {
  const ref = useRef<HTMLSpanElement>(null);
  const was = useRef(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (on) {
      was.current = true;
      const run = el.animate(
        [
          { transform: "scaleX(0)", opacity: 1 },
          { transform: "scaleX(.9)", opacity: 1 },
        ],
        { duration: ms(1500), easing: EASE_OUT, fill: "forwards" },
      );
      return () => run.cancel();
    }
    if (!was.current) return;
    was.current = false;
    el.animate(
      [
        { transform: "scaleX(.9)", opacity: 1 },
        { transform: "scaleX(1)", opacity: 1, offset: 0.4 },
        { transform: "scaleX(1)", opacity: 0 },
      ],
      { duration: ms(500) },
    );
  }, [on]);
  return <span ref={ref} aria-hidden className="absolute inset-x-0 bottom-0 h-[3px] origin-left scale-x-0 bg-accent" />;
}

function ConnectLink({ onClick }: { onClick: () => void }) {
  return (
    <Link
      href="/onboarding"
      onClick={onClick}
      className={cn(
        PRESS,
        "mx-auto mt-1 flex min-h-12 w-fit shrink-0 items-center gap-2 rounded-md px-4 text-sm font-bold text-accent",
      )}
    >
      <Plus aria-hidden className="size-[18px]" />
      Connect a league
    </Link>
  );
}

function Sheet({ onClosed, onNavigate }: { onClosed: () => void; onNavigate: (href: string) => void }) {
  const refresher = useRefreshAction();
  const desktop = useIsDesktop();
  const path = usePathname();
  const { leagues, league, recent, setLeagueId, isLoading } = useLeague();
  const query = useLeagues();
  const online = useOnline();
  const now = useNow();

  const [view, setView] = useState<"main" | "picker" | "list">("main");
  // The order as the picker opened, so rows don't jump under the thumb after a pick.
  const [order, setOrder] = useState<number[]>(recent);
  // Two recents on a short phone, so the picker fits without scrolling (mockup).
  const [shown] = useState(() => (window.matchMedia("(max-height: 700px)").matches ? 2 : 3));
  const [search, setSearch] = useState("");
  const [going, setGoing] = useState<string | null>(null);

  const content = useRef<HTMLDivElement>(null);
  const lower = useRef<HTMLDivElement>(null);
  const recents = useRef<HTMLDivElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const who = useRef<HTMLButtonElement>(null);
  const all = useRef<HTMLButtonElement>(null);
  const grewFrom = useRef<number | null>(null);
  const after = useRef<ReturnType<typeof setTimeout>>(null);
  const leaving = useRef(false);

  const dialog = () => content.current?.closest<HTMLElement>('[role="dialog"]') ?? null;

  /** Back down the way it came up, then unmount. Stable: BottomSheet restores focus when it changes. */
  const close = useCallback(async () => {
    if (leaving.current) return;
    leaving.current = true;
    const sheet = content.current?.closest<HTMLElement>('[role="dialog"]');
    if (sheet?.parentElement) {
      sheet.parentElement.style.pointerEvents = "none"; // taps fall through while it leaves
      sheet.previousElementSibling?.animate([{ opacity: 1 }, { opacity: 0 }], { duration: ms(200), fill: "both" });
      // Read before a swipe's offset is reset, so it carries on from under the thumb.
      await slide(sheet, getComputedStyle(sheet).transform, "translateY(100%)", 200).finished;
    }
    onClosed();
  }, [onClosed]);

  useEffect(() => () => void (after.current && clearTimeout(after.current)), []);

  // The page can change under the sheet (the phone's Back), and a wide window has no sheet.
  const openedOn = useRef(path);
  useEffect(() => {
    if (path !== openedOn.current) void close();
  }, [path, close]);
  useEffect(() => {
    if (desktop) onClosed(); // at once: it is already hidden, but still holds scroll and Tab
  }, [desktop, onClosed]);

  const picker = pickerFor(leagues, order, order[0] ?? league?.id ?? null, shown);

  function openPicker() {
    const at = pickerFor(leagues, recent, league?.id ?? null, shown);
    setOrder(at.all.map((l) => l.id));
    const sheet = dialog();
    grewFrom.current = sheet?.offsetHeight ?? null;
    setView("picker");
  }

  // The sheet grows upward: it slides up while its lower half slides down as far, so the screens
  // and the league row never move.
  useLayoutEffect(() => {
    const sheet = dialog();
    const from = grewFrom.current;
    grewFrom.current = null;
    if (view !== "picker" || from == null || !sheet || !lower.current) return;
    const grown = sheet.offsetHeight - from;
    slide(sheet, `translateY(${grown}px)`, "none", 250);
    slide(lower.current, `translateY(${-grown}px)`, "none", 250);
    recents.current?.querySelector<HTMLElement>("button:last-of-type")?.focus({ preventScroll: true });
  }, [view]);

  async function closePicker() {
    const sheet = dialog();
    const height = recents.current?.offsetHeight ?? 0;
    if (!sheet || !lower.current) return setView("main");
    const moves = [
      slide(sheet, "none", `translateY(${height}px)`, 200),
      slide(lower.current, "none", `translateY(${-height}px)`, 200),
    ];
    await Promise.all(moves.map((a) => a.finished)).catch(() => {});
    flushSync(() => setView("main"));
    moves.forEach((a) => a.cancel());
    who.current?.focus({ preventScroll: true });
  }

  function openList() {
    setSearch("");
    setView("list");
  }

  useLayoutEffect(() => {
    if (view !== "list" || !panel.current) return;
    dialog()?.scrollTo({ top: 0 });
    slide(panel.current, "translateY(100%)", "none", 300);
    panel.current.querySelector<HTMLElement>("button")?.focus({ preventScroll: true });
  }, [view]);

  /** Back to the picker it was opened from, or all the way to the sheet after a pick. */
  async function closeList(to: "main" | "picker") {
    if (panel.current) await slide(panel.current, "none", "translateY(100%)", 200).finished.catch(() => {});
    flushSync(() => setView(to));
    (to === "picker" ? all.current : who.current)?.focus({ preventScroll: true });
  }

  /** Switch, let the mark land, then close only the picker. */
  function pick(id: number) {
    setLeagueId(id);
    if (after.current) clearTimeout(after.current);
    after.current = setTimeout(() => void (view === "list" ? closeList("main") : closePicker()), ms(200));
  }

  // Escape steps back one level before it closes the sheet. Capture phase, so this runs before
  // BottomSheet's own Escape.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && view !== "main") {
        e.preventDefault();
        void (view === "list" ? closeList("picker") : closePicker());
      }
    };
    document.addEventListener("keydown", onKey, true);
    return () => document.removeEventListener("keydown", onKey, true);
  });

  const load = loadState(query);
  const state = league
    ? headState(league, {
        now,
        offline: !online,
        busy: refresher.refreshingId === league.id,
        blocked: refresher.busy,
      })
    : null;
  const elsewhere = signInNeededElsewhere(leagues, league?.id ?? null);
  const several = leagues.length > 1;
  const at = going ?? path;
  const { box: screensBox, mark: voltMark } = useSlidingMark('[data-on="true"] [data-icon]');

  const inside = league && state && (
    <>
      <Tile name={league.name} />
      <span className="min-w-0 flex-1 leading-tight">
        <b className="block truncate font-display text-[1.02rem] font-extrabold tracking-[-0.01em]">{league.name}</b>
        {/* "Another league needs sign-in" sits here, so the league name keeps its width. */}
        <small
          role={state.tone === "bad" ? "alert" : undefined}
          aria-live="polite"
          className={cn(
            "flex flex-wrap items-center gap-x-1.5 text-[0.8rem] text-ink-lo",
            state.tone === "warn" && "font-bold text-warn",
            state.tone === "bad" && "font-bold text-bad",
          )}
        >
          {state.line}
          {elsewhere && <Tag>SIGN IN</Tag>}
        </small>
      </span>
    </>
  );
  const WHO = "flex min-w-0 flex-1 items-center gap-2.5 p-2.5 pl-3 text-left";

  return (
    <BottomSheet
      onClose={close}
      label="More"
      closeHandle
      trapFocus
      className="scrollbar-none max-h-[calc(100dvh-24px)] border-t border-line bg-page pb-[calc(8px+env(safe-area-inset-bottom))] pt-8"
    >
      <div ref={content} className="grid grid-cols-[minmax(0,1fr)] overflow-clip px-px">
        <div className="col-start-1 row-start-1 self-end" inert={view === "list"}>
          {view !== "main" && (
            <div ref={recents} className="pt-3.5">
              <LeagueRows
                leagues={picker.recent}
                currentId={league?.id ?? null}
                now={now}
                onPick={pick}
                label="Recent leagues"
                className="h-[52px]"
              >
                {picker.more && (
                  <button
                    ref={all}
                    type="button"
                    onClick={openList}
                    className={cn(
                      PRESS,
                      "flex h-14 w-full items-center justify-center gap-1.5 border-b border-line font-extrabold text-accent",
                    )}
                  >
                    All {leagues.length} leagues
                    {picker.all.slice(1 + shown).some((l) => rowState(l, now).tag === "SIGN IN") && <Tag>SIGN IN</Tag>}
                  </button>
                )}
              </LeagueRows>
            </div>
          )}
          <div ref={lower} className="relative z-[1] bg-page pt-3.5">
            <div className={cn(CARD, "relative flex min-h-[68px] items-stretch overflow-hidden")}>
              {isLoading ? (
                <div role="status" aria-label="Loading leagues" className={WHO}>
                  <span className="size-10 shrink-0 rounded-[10px] bg-high" />
                  <span className="grid flex-1 gap-2">
                    <span className="h-3 w-2/3 rounded bg-high" />
                    <span className="h-2 w-2/5 rounded bg-high" />
                  </span>
                </div>
              ) : !league || !state ? (
                load === "failed" ? (
                  <button type="button" onClick={() => void query.refetch()} className={cn(PRESS, WHO, "font-bold")}>
                    Couldn&apos;t load your leagues. Try again.
                  </button>
                ) : (
                  <div className={cn(WHO, "font-bold")}>No league yet</div>
                )
              ) : several ? (
                <button
                  ref={who}
                  type="button"
                  aria-expanded={view === "picker"}
                  aria-label={`Switch league. Now ${league.name}, ${state.line}${elsewhere ? ". Another league needs sign-in" : ""}`}
                  onClick={() => (view === "picker" ? void closePicker() : openPicker())}
                  className={cn(PRESS, WHO)}
                >
                  {inside}
                  <ChevronUp
                    aria-hidden
                    className={cn(
                      "size-[18px] shrink-0 text-ink-lo transition-transform duration-200",
                      view === "picker" && "rotate-180",
                    )}
                  />
                </button>
              ) : (
                <div className={WHO}>{inside}</div>
              )}
              {state && (
                <button
                  type="button"
                  disabled={state.off}
                  onClick={() => {
                    if (state.kind === "refresh") return refresher.refresh();
                    void close();
                    if (state.href) onNavigate(state.href);
                  }}
                  className={cn(
                    PRESS,
                    "flex w-[72px] shrink-0 flex-col items-center justify-center gap-[3px] border-l border-line text-xs font-bold disabled:cursor-not-allowed disabled:text-ink-lo",
                  )}
                >
                  {state.kind === "reconnect" ? (
                    <KeyRound aria-hidden className="size-5" />
                  ) : (
                    <RefreshCw
                      aria-hidden
                      className={cn("size-5", state.label === "Syncing" && "animate-spin motion-reduce:animate-none")}
                    />
                  )}
                  {state.label}
                </button>
              )}
              <SyncBar on={state?.label === "Syncing"} />
            </div>

            <nav aria-label="Screens">
              <div ref={screensBox} className="relative mt-3 grid grid-cols-2 gap-2">
                <span
                  ref={voltMark}
                  aria-hidden
                  className={cn(
                    MARK,
                    "w-10 rounded-full bg-brand shadow-[inset_0_0_0_1px_var(--accent)] transition-transform",
                  )}
                />
                {MORE_SCREENS.map(({ href, label, icon: Icon }) => {
                  const on = at.startsWith(href);
                  const wide = href === "/settings";
                  return (
                    <Link
                      key={href}
                      href={href}
                      data-on={on}
                      aria-current={on ? "page" : undefined}
                      onClick={() => {
                        setGoing(href); // the Volt mark slides while the sheet leaves
                        void close();
                      }}
                      onNavigate={(e) => {
                        e.preventDefault();
                        onNavigate(href);
                      }}
                      className={cn(
                        PRESS,
                        "flex rounded-lg bg-raised p-2.5 text-[1.02rem] font-bold shadow-[inset_0_0_0_1px_var(--line)]",
                        wide ? "col-span-2 h-[52px] items-center gap-3" : "h-20 flex-col items-start justify-between",
                        on && "font-extrabold shadow-[inset_0_0_0_1.5px_var(--ink-hi)]",
                      )}
                    >
                      <span
                        data-icon
                        className={cn(
                          "z-[1] grid h-[30px] w-10 shrink-0 place-items-center transition-colors",
                          on && "text-on-brand",
                        )}
                      >
                        <Icon aria-hidden className="size-[22px]" />
                      </span>
                      <span className={cn("leading-tight", !wide && "pl-2")}>{label}</span>
                    </Link>
                  );
                })}
              </div>
            </nav>
            <ConnectLink onClick={() => void close()} />
          </div>
        </div>

        {view === "list" && (
          <div
            ref={panel}
            className="relative z-[11] col-start-1 row-start-1 -mx-px flex max-h-[calc(100dvh-79px)] min-h-0 flex-col bg-page px-px"
          >
            <div className="flex min-h-[52px] shrink-0 items-center gap-1">
              <button
                type="button"
                aria-label="Back"
                onClick={() => void closeList("picker")}
                className={cn(PRESS, "-ml-2.5 grid size-11 shrink-0 place-items-center rounded-md")}
              >
                <ChevronLeft aria-hidden className="size-[22px]" />
              </button>
              <h2 className="font-display text-[1.15rem] font-extrabold">Leagues</h2>
            </div>
            {leagues.length > SEARCH_OVER && (
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search leagues"
                aria-label="Search leagues"
                className="mb-2.5 h-[46px] w-full shrink-0 rounded-md border border-line bg-raised px-3 text-base"
              />
            )}
            <div className="scrollbar-none min-h-0 flex-1 overflow-y-auto overscroll-contain py-px">
              {searchLeagues(picker.all, search).length === 0 ? (
                <p className={cn(CARD, "mx-px px-3 py-4")}>No league matches.</p>
              ) : (
                <LeagueRows
                  leagues={searchLeagues(picker.all, search)}
                  currentId={league?.id ?? null}
                  now={now}
                  onPick={pick}
                  label="All leagues"
                  className="h-14"
                />
              )}
            </div>
            <ConnectLink onClick={() => void close()} />
          </div>
        )}
      </div>
    </BottomSheet>
  );
}

export function MoreSheet({
  open,
  onClose,
  onNavigate,
}: {
  open: boolean;
  onClose: () => void;
  /** Go to a screen picked here; the caller outlives the sheet and knows when it has arrived. */
  onNavigate: (href: string) => void;
}) {
  return open ? <Sheet onClosed={onClose} onNavigate={onNavigate} /> : null;
}
