"use client";

/**
 * The score strip grown into the Matchup scoreboard (ADR-129, ADR-134): league line with the
 * week switcher, one line per team (avatar, name, record and projection, the score big), the
 * Volt split bar with the win chance or "Won by", and on the last night the "needs" line. On
 * scroll it collapses into the slim strip that stays pinned.
 */
import Link from "next/link";
import { useLayoutEffect, useRef, useState } from "react";

import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, initials, recordLabel } from "@/lib/format";
import { boardScores, gameState, needsLine, resultLine } from "@/lib/matchup";

import { Logo } from "./logo";
import { StateTag } from "./state-tag";
import { WeekStepper } from "./week-stepper";

type Matchup = Schemas["MatchupOut"];
type Side = Schemas["TeamSide"];

/** Initials in `ink` on `raised` (a team's own picture when it has one); the user's is inverted. */
export function TeamAvatar({ side, me }: { side: Pick<Side, "name" | "avatar_url">; me?: boolean }) {
  const [failed, setFailed] = useState(false);
  return (
    <span
      aria-hidden
      className={cn(
        "grid size-[34px] shrink-0 place-items-center overflow-hidden rounded-full border font-display text-[0.74rem] font-extrabold",
        me ? "border-ink bg-ink text-raised" : "border-line bg-overlay text-ink",
      )}
    >
      {side.avatar_url && !failed ? (
        // Sleeper avatars are not in the image allow-list; a plain img keeps them out of our cache.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={side.avatar_url} alt="" className="size-full object-cover" onError={() => setFailed(true)} />
      ) : (
        initials(side.name)
      )}
    </span>
  );
}

function TeamLine({
  side,
  score,
  leads,
  me,
  projection,
}: {
  side: Side;
  score: number;
  leads: boolean;
  me: boolean;
  projection: number;
}) {
  return (
    <div className="flex items-center gap-2.5 py-1.5">
      <TeamAvatar side={side} me={me} />
      <div className="min-w-0 flex-1 leading-tight">
        <div className="truncate font-display text-[0.92rem] font-extrabold">{side.name}</div>
        <div className="nums text-[0.76rem] text-ink-lo">
          {recordLabel(side.record)}, proj {f1(projection)}
        </div>
      </div>
      <span className={cn("stat text-[2.1rem] [font-variant-numeric:proportional-nums]", !leads && "text-ink-lo")}>
        {f1(score)}
      </span>
    </div>
  );
}

/** The grown board's content. `userTeamId` says which side gets the inverted avatar. */
export function GrownBoard({ m, userTeamId }: { m: Matchup; userTeamId: number | null | undefined }) {
  const opp = m.opponent!;
  const state = gameState(m);
  const { mine, theirs, projected } = boardScores(m);
  const chance = m.outlook?.win_probability ?? null;
  const result = resultLine(state, mine, theirs, chance, opp.name);
  const need = state === "live" ? needsLine(m) : null;
  const myLead = mine >= theirs;
  return (
    <div className="mx-auto max-w-[1600px] px-4 pb-3 lg:px-8 pt-[calc(env(safe-area-inset-top)+6px)]">
      <div className="flex h-11 items-center gap-2.5">
        <Link href="/" aria-label="No Huddle, home" className="grid size-11 shrink-0 place-items-center lg:hidden">
          <Logo size={28} />
        </Link>
        {/* No league name here: the sidebar and the More menu say which league (ADR-145). */}
        <span className="flex-1" />
        <StateTag state={state} projected={projected} />
        <span className="-mr-3">
          <WeekStepper />
        </span>
      </div>
      {/* Desktop: the two teams side by side, so the whole box score fits under the board. */}
      <div className="lg:grid lg:grid-cols-2 lg:gap-x-10">
        <TeamLine
          side={m.me}
          score={mine}
          leads={myLead}
          me={m.me.team_id === userTeamId}
          projection={m.me.projected_total}
        />
        <div className="border-t border-line lg:hidden" />
        <TeamLine
          side={opp}
          score={theirs}
          leads={!myLead}
          me={opp.team_id === userTeamId}
          projection={opp.projected_total}
        />
      </div>
      {chance != null && (
        <div
          role="img"
          aria-label={`${Math.round(chance * 100)}% chance to win for ${m.me.name}`}
          className="mt-3 h-2 overflow-hidden rounded-full bg-overlay"
        >
          <div
            className="h-full rounded-full bg-brand shadow-[inset_0_0_0_1.5px_var(--accent)]"
            style={{ width: `${Math.round(chance * 100)}%` }}
          />
        </div>
      )}
      {result && (
        <div className="mt-1.5 flex items-baseline justify-between nums">
          <b
            className={cn(
              "font-display text-[1.05rem] font-black",
              result.tone === "win" && "text-good",
              result.tone === "loss" && "text-bad",
            )}
          >
            {result.main}
          </b>
          {result.other && <span className="text-[0.8rem] text-ink-lo">{result.other}</span>}
        </div>
      )}
      {need && (
        <div className="mt-2.5 flex items-baseline justify-between gap-2 border-t border-line pt-2">
          <b className="font-display text-base font-extrabold">{need.text}</b>
          <small className="nums text-[0.78rem] font-semibold text-ink-lo">{need.small}</small>
        </div>
      )}
    </div>
  );
}

const clamp = (v: number) => Math.min(1, Math.max(0, v));

/**
 * The grown board laid over the slim strip. Its height follows the page scroll one to one, so its
 * foot stays on the first row (a spacer the height of the extra keeps the rows where they are).
 * Over the middle of the way the board fades out, then the slim strip fades in and settles into
 * place, never both at once. Let go part way and it settles open or slim; tapping the slim strip
 * (in the header) scrolls back up.
 */
export function GrownLayer({
  m,
  userTeamId,
  headerRef,
  slimRef,
  onSpace,
}: {
  m: Matchup;
  userTeamId: number | null | undefined;
  headerRef: React.RefObject<HTMLElement | null>;
  slimRef: React.RefObject<HTMLDivElement | null>;
  onSpace: (px: number) => void;
}) {
  const layer = useRef<HTMLDivElement>(null);
  const inner = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const el = layer.current;
    const body = inner.current;
    const header = headerRef.current;
    const slim = slimRef.current;
    if (!el || !body || !header || !slim) return;
    let extra = 0;
    let bodyH = 0;
    let settle: ReturnType<typeof setTimeout> | undefined;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");

    const draw = () => {
      const p = extra > 0 ? clamp(window.scrollY / extra) : 1;
      el.style.height = `${bodyH - extra * p}px`;
      const out = clamp((p - 0.3) / 0.4);
      const inn = clamp((p - 0.72) / 0.28);
      body.style.opacity = String(1 - out);
      slim.style.opacity = String(inn);
      slim.style.transform = `translateY(${(1 - inn) * 8}px)`;
      const collapsed = p >= 1;
      body.inert = collapsed;
      slim.inert = !collapsed;
    };
    const measure = () => {
      bodyH = body.offsetHeight;
      extra = Math.max(0, bodyH - header.clientHeight);
      onSpace(extra);
      draw();
    };
    // Settle open or slim once the scrolling has stopped and no finger is down (a held-still drag
    // sends no scroll events and must not be snapped under the finger).
    let touching = false;
    const later = () => {
      clearTimeout(settle);
      settle = setTimeout(() => {
        if (touching) return;
        const y = window.scrollY;
        if (y > 0 && y < extra)
          window.scrollTo({ top: y < extra / 2 ? 0 : extra, behavior: reduce.matches ? "auto" : "smooth" });
      }, 140);
    };
    const onScroll = () => {
      draw();
      later();
    };
    const down = () => (touching = true);
    const up = () => {
      touching = false;
      later();
    };

    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(body);
    ro.observe(header);
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("touchstart", down, { passive: true });
    window.addEventListener("touchend", up, { passive: true });
    window.addEventListener("touchcancel", up, { passive: true });
    return () => {
      ro.disconnect();
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("touchstart", down);
      window.removeEventListener("touchend", up);
      window.removeEventListener("touchcancel", up);
      clearTimeout(settle);
      slim.style.opacity = "";
      slim.style.transform = "";
      slim.inert = false;
      onSpace(0);
    };
  }, [headerRef, slimRef, onSpace]);

  return (
    <div ref={layer} className="absolute inset-x-0 top-0 z-0 overflow-hidden bg-raised shadow-[0_1px_0_var(--line)]">
      <div ref={inner} className="absolute inset-x-0 bottom-0">
        <GrownBoard m={m} userTeamId={userTeamId} />
      </div>
    </div>
  );
}
