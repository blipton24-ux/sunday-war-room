"use client";

import { useState } from "react";

import {
  bestAndWorst,
  type Call,
  callTitle,
  guessLines,
  inRangeText,
  isRight,
  lastName,
  PAST_SEASONS,
  pointsLine,
  positionLines,
  signed,
  weekStrip,
} from "@/lib/accuracy";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";

type Accuracy = Schemas["AccuracyOut"];

/**
 * The Accuracy posters (ADR-160): the one screen that uses the position colors as full panels.
 * Ink text on every color, in both themes. Lineup calls first, then the projections.
 */
export function AccuracyPosters({ a }: { a: Accuracy }) {
  const g = guessLines(a);
  const best = a.calls && bestAndWorst(a.calls.calls);
  const full = g != null; // from week 2 on; before that there are only two or three posters
  return (
    <div className={cn("mt-3.5 grid gap-2.5 lg:gap-3", full ? "lg:grid-cols-[1.05fr_1fr_1fr]" : "lg:grid-cols-2")}>
      <CallsPoster a={a} big={!full} />
      {best && <BestCall best={best.best} worst={best.worst} over={a.season_over} wide={!full} />}
      {g && a.guess ? (
        <>
          <Poster color="bg-brand" className={best ? undefined : "lg:col-span-2"} title={g.title}>
            <Arrows at={["left-10 top-[40%] w-[420px]"]} />
            <Huge>{`${a.guess.won}–${a.guess.lost}`}</Huge>
            <p>
              <b className="font-extrabold">{g.strong}</b>
              {g.rest}
            </p>
            <p className="text-[0.95rem] font-normal!">{g.small}</p>
          </Poster>
          <Positions byPosition={a.guess.by_position} />
        </>
      ) : (
        <>
          {a.week != null && a.in_range != null && (
            <Poster color="bg-brand" title="Players who landed in the range we gave">
              <Arrows at={["left-10 top-[40%] w-[420px]"]} />
              <Huge>{inRangeText(a.in_range)}</Huge>
              <p>
                We aim for 4 in 5. From week 2 we also keep score against a simple guess: each player&apos;s average.
              </p>
            </Poster>
          )}
          <PastSeasons color={a.week == null ? "bg-brand" : "bg-pos-k"} />
        </>
      )}
    </div>
  );
}

function CallsPoster({ a, big }: { a: Accuracy; big: boolean }) {
  const [open, setOpen] = useState(false);
  const { calls } = a;
  const list = calls?.calls ?? [];
  const worth = calls && pointsLine(calls);
  const strip = weekStrip(a);
  return (
    <Poster color="bg-pos-rb" title="Our lineup calls" className={a.week == null ? undefined : "lg:row-span-2"}>
      {list.length === 0 && <Arrows at={["left-16 top-[26%] w-[420px]"]} />}
      <Huge className={big ? "lg:text-[clamp(9rem,19vw,18rem)]!" : "lg:text-[clamp(7rem,12.5vw,13rem)]!"}>
        {`${calls?.right ?? 0}–${calls?.wrong ?? 0}`}
      </Huge>
      {list.length > 0 && (
        <div
          role="img"
          aria-label={`${calls!.right} right, ${calls!.wrong} wrong`}
          className={cn("grid gap-1.5", list.length < 5 ? "grid-cols-[repeat(4,4rem)]" : "max-w-md grid-cols-5")}
        >
          {list.map((c, i) => (
            <Stamp key={i} right={isRight(c)} index={i} />
          ))}
        </div>
      )}
      <p className="lg:text-[1.3rem]">
        {worth ? (
          <>
            {worth.lead}
            <b className="font-extrabold">{worth.strong}</b>
            {worth.rest}
          </>
        ) : calls ? (
          "Each week we tell you who to start. After the games, we keep score here."
        ) : (
          "Pick your team in Settings, and we'll keep score of our calls for it."
        )}
      </p>
      <div className="grid gap-2.5 lg:mt-auto">
        {strip.calls.map((c, i) => (
          <div
            key={i}
            className="flex items-center justify-between gap-3 rounded-lg bg-on-brand px-3.5 py-3 font-semibold text-white"
          >
            <span>{`Week ${c.week}: ${callTitle(c)}`}</span>
            <span className="stat text-[1.5rem] text-pos-rb">{signed(c.gain)}</span>
          </div>
        ))}
        {strip.note && <p className="rounded-lg bg-on-brand px-3.5 py-3 text-[1.02rem]! text-white">{strip.note}</p>}
        {list.length > 1 && (
          <>
            <button
              type="button"
              aria-expanded={open}
              aria-controls="accuracy-calls"
              onClick={() => setOpen(!open)}
              className="min-h-12 rounded-lg border-[3px] border-on-brand font-display font-extrabold transition-colors duration-150 active:bg-on-brand/10 focus-visible:outline-on-brand"
            >
              {open ? "Hide the calls" : `See all ${list.length} calls`}
            </button>
            {open && (
              <ul
                id="accuracy-calls"
                className="divide-y divide-white/20 rounded-lg bg-on-brand px-3.5 py-0.5 text-white"
              >
                {[...list].reverse().map((c, i) => (
                  <CallRow key={i} c={c} />
                ))}
              </ul>
            )}
          </>
        )}
      </div>
    </Poster>
  );
}

function CallRow({ c }: { c: Call }) {
  const verdict = isRight(c) ? "Right" : "Wrong";
  return (
    <li className="flex min-h-14 items-center justify-between gap-3 py-1.5 leading-tight">
      <span className="font-bold">
        {c.player_out ? `Start ${lastName(c.player_in)}, sit ${lastName(c.player_out)}` : `Start ${callTitle(c)}`}
        <span className="block text-[0.88rem] font-normal text-white/80">
          {`Week ${c.week}: ${Math.round(c.points_in)} to ${Math.round(c.points_out)}`}
          {c.made != null && (c.made ? ", you made it" : ", you skipped it")}
        </span>
      </span>
      <span className="shrink-0 text-right">
        <span className="stat block text-[1.25rem]">{signed(c.gain)}</span>
        <span className="text-[0.8rem] font-bold text-white/80">{verdict}</span>
      </span>
    </li>
  );
}

function BestCall({ best, worst, over, wide }: { best: Call; worst: Call | null; over: boolean; wide: boolean }) {
  const box = "rounded-lg border-[3px] border-on-brand px-3 pt-2.5 pb-2";
  const number = "stat block text-[4.5rem] tracking-[-0.05em]! [font-variant-numeric:normal]!";
  return (
    <Poster
      color="bg-pos-wr"
      title={over ? "Call of the year" : "Best call so far"}
      className={wide ? "lg:order-last lg:col-span-2" : undefined}
    >
      <Arrows
        at={["-left-24 top-[52%] w-[330px]", "left-[60px] top-[52%] w-[330px]", "left-[210px] top-[52%] w-[330px]"]}
      />
      <p>{`Week ${best.week}: ${callTitle(best)}`}</p>
      <div className="animate-poster-pop grid grid-cols-2 gap-2">
        <div className={cn(box, "bg-on-brand text-white")}>
          <span className="block truncate font-bold">{lastName(best.player_in)}</span>
          <span className={number}>{Math.round(best.points_in)}</span>
        </div>
        <div className={box}>
          <span className="block truncate font-bold">{best.player_out ? lastName(best.player_out) : "Empty spot"}</span>
          <span className={number}>{Math.round(best.points_out)}</span>
        </div>
      </div>
      <p>
        {worst
          ? `One we'd like back: ${callTitle(worst)}, week ${worst.week} (${signed(worst.gain)}).`
          : "No misses yet."}
      </p>
    </Poster>
  );
}

function Positions({ byPosition }: { byPosition: Record<string, number> }) {
  const { title, bars, note } = positionLines(byPosition);
  const top = Math.max(...bars.map((b) => b.pct), 1);
  return (
    <Poster color="bg-pos-k" title={title} className="lg:col-span-2">
      <ul className="grid gap-1.5">
        {bars.map((b, i) => (
          <li
            key={b.name}
            className="grid h-[34px] grid-cols-[7rem_1fr_3.25rem] items-center gap-2.5 font-bold whitespace-nowrap"
          >
            {b.name}
            {/* drawn to scale: the longest bar is the biggest lead */}
            <span
              aria-hidden
              className="animate-poster-grow h-[26px] rounded-r-[5px] bg-on-brand"
              style={{ width: `${(b.pct / top) * 100}%`, animationDelay: `${150 + i * 80}ms` }}
            />
            <span className="stat text-right text-[1.3rem]">{b.pct}%</span>
          </li>
        ))}
      </ul>
      <p>{note}</p>
    </Poster>
  );
}

function PastSeasons({ color }: { color: string }) {
  const { won, lost, first, last } = PAST_SEASONS;
  return (
    <Poster color={color} title="We went 4 for 4 on past seasons">
      <Huge>{`${won}–${lost}`}</Huge>
      <p>{`From ${first} to ${last}, our projections landed closer than guessing each player's average, every year.`}</p>
    </Poster>
  );
}

/* ------------------------------------------------------------------ the parts of a poster */
function Poster({
  color,
  title,
  className,
  children,
}: {
  color: string;
  title: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <section
      aria-label={title}
      className={cn(
        "relative isolate flex min-w-0 flex-col gap-3.5 overflow-hidden rounded-[10px] px-[18px] py-[22px] text-on-brand",
        "[&_p]:text-[1.1rem] [&_p]:leading-[1.35] [&_p]:font-semibold [&_p]:text-pretty",
        color,
        className,
      )}
    >
      <h2 className="font-display text-[1.6rem] leading-[1.1] font-extrabold tracking-[-0.02em] text-balance">
        {title}
      </h2>
      {children}
    </section>
  );
}

function Huge({ children, className }: { children: string; className?: string }) {
  return (
    <p
      className={cn(
        // proportional figures, like the big scoreboard score (ADR-116)
        "animate-poster-pop -ml-1.5 font-display text-[clamp(6.5rem,34vw,8.25rem)]! leading-[0.86]! font-black! tracking-[-0.045em] whitespace-nowrap",
        className,
      )}
    >
      {children}
    </p>
  );
}

/** The logo's arrowhead, faint and oversized behind the words. */
function Arrows({ at }: { at: string[] }) {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 -z-10">
      {at.map((position, i) => (
        <svg
          key={position}
          viewBox="0 0 56 36"
          className={cn("animate-poster-drive absolute fill-on-brand/10", position)}
          style={{ animationDelay: `${i * 70}ms` }}
        >
          <path d="M9 0H24L36.4 18 15 36H0L21.4 18Z" />
        </svg>
      ))}
    </div>
  );
}

function Stamp({ right, index }: { right: boolean; index: number }) {
  return (
    <span
      className={cn(
        "animate-poster-stamp grid aspect-square place-items-center rounded-lg",
        right ? "bg-on-brand" : "border-[3px] border-on-brand",
      )}
      style={{ animationDelay: `${250 + index * 70}ms` }}
    >
      <svg
        aria-hidden
        viewBox="0 0 24 24"
        className={cn("w-[58%] fill-none stroke-4", right ? "stroke-pos-rb" : "stroke-on-brand")}
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d={right ? "m5 13 5 5L19 7" : "M6 6l12 12M18 6 6 18"} />
      </svg>
    </span>
  );
}
