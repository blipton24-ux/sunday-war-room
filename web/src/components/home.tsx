"use client";

/**
 * Home's parts (ADR-121): gauges, the swap card, item rows, "You're set", the recap card and
 * the other leagues. Words and numbers come from lib/home.ts.
 */
import { ArrowLeftRight, Check, ChevronRight, Trophy, type LucideIcon } from "lucide-react";
import Link from "next/link";

import { PlayerAvatar } from "@/components/player/avatar";
import { Card, Chip } from "@/components/ui/primitives";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, lastName } from "@/lib/format";
import {
  gauges,
  locksToday,
  newsSub,
  otherLeagueLine,
  plural,
  questionableTitle,
  recapLine,
  swapReason,
  timeLabel,
  tradeSub,
  waiverSub,
  type Gauge,
} from "@/lib/home";

type Ref = Pick<Schemas["PlayerRef"], "name" | "nfl_team" | "position" | "headshot_url">;

const TONE: Record<Gauge["tone"], string> = {
  good: "var(--good)",
  warn: "var(--warn)",
  ink: "var(--ink-hi)",
};

function Dial({ g }: { g: Gauge }) {
  const [r, cx, cy, s] = [40, 48, 50, 9];
  const at = (t: number, rad = r) =>
    [cx - rad * Math.cos(Math.PI * t), cy - rad * Math.sin(Math.PI * t)] as const;
  const [x0, y0] = at(0);
  const [x1, y1] = at(1);
  const [xp, yp] = at(Math.min(Math.max(g.fill, 0), 1));
  return (
    <svg viewBox="0 0 96 56" className="size-full" aria-hidden>
      <path
        d={`M${x0} ${y0} A${r} ${r} 0 0 1 ${x1} ${y1}`}
        fill="none"
        stroke="var(--high)"
        strokeWidth={s}
        strokeLinecap="round"
      />
      {g.fill > 0 && (
        <path
          d={`M${x0} ${y0} A${r} ${r} 0 0 1 ${xp} ${yp}`}
          fill="none"
          stroke={TONE[g.tone]}
          strokeWidth={s}
          {...(g.soft ? { strokeDasharray: "3 5" } : { strokeLinecap: "round" as const })}
        />
      )}
      {g.tick != null && (
        <line
          x1={at(g.tick, r + 7)[0]}
          y1={at(g.tick, r + 7)[1]}
          x2={at(g.tick, r - 7)[0]}
          y2={at(g.tick, r - 7)[1]}
          stroke="var(--ink-hi)"
          strokeWidth={2}
        />
      )}
    </svg>
  );
}

export function HomeGauges({ data }: { data: Schemas["HomeGauges"] }) {
  const all = gauges(data);
  const note = all.find((g) => g.note)?.note;
  return (
    <Card className="@container overflow-hidden p-0">
      {/* three across, down to a 320px phone; large text: one dial per row */}
      <div className="grid grid-cols-3 gap-1.5 px-2 py-3 text-center @max-[16em]:grid-cols-1 @max-[16em]:gap-4">
        {all.map((g) => (
          <div key={g.title} role="img" aria-label={g.label} className="min-w-0">
            <div className="relative mx-auto aspect-[96/56] w-24 max-w-full">
              <Dial g={g} />
              <span className="stat absolute inset-x-0 bottom-0 leading-none">
                {g.over && <small className="block text-[0.66rem] font-extrabold">{g.over}</small>}
                {/* a word has to sit inside the arc: smaller than a number */}
                <b
                  className={cn(
                    "block",
                    // the longest value: shrinks with a narrow card, not when stacked
                    g.value === "Champion"
                      ? "pb-0.5 text-[min(0.8rem,4cqw)] @max-[16em]:text-[0.8rem]"
                      : "text-[1.2rem]",
                  )}
                >
                  {g.value}
                </b>
              </span>
            </div>
            <h4 className="mt-1.5 flex items-center justify-center gap-1 font-display text-[0.82rem] font-extrabold">
              {g.trophy && <Trophy className="size-[1em] shrink-0" aria-hidden />}
              {g.title}
            </h4>
            <p className="text-[0.72rem] leading-tight text-ink-lo">{g.caption}</p>
          </div>
        ))}
      </div>
      {note && <p className="border-t border-line px-3 py-2.5 text-[0.82rem] text-ink-mid">{note}</p>}
    </Card>
  );
}

function Avatar({ p, size = 38 }: { p: Ref; size?: number }) {
  return (
    <PlayerAvatar
      name={p.name}
      team={p.nfl_team}
      position={p.position}
      imageUrl={p.headshot_url}
      size={size}
    />
  );
}

/** A small outlined time tag ("locks 1:00 pm", "11:30 am"). */
const TimeTag = ({ children }: { children: React.ReactNode }) => (
  <Chip tone="final" className="text-[0.7rem]">
    {children}
  </Chip>
);

const Gain = ({ n, unit = "" }: { n: number; unit?: string }) => (
  <span className="nums whitespace-nowrap font-extrabold text-good">
    +{f1(n)}
    {unit}
  </span>
);

export function SwapCard({ swaps }: { swaps: Schemas["SwapOut"][] }) {
  const total = swaps.reduce((sum, s) => sum + s.gain, 0);
  return (
    <Card className="overflow-hidden p-0">
      <div className="flex items-center gap-2.5 px-3 pb-1 pt-3">
        <b className="flex-1 font-display text-[1.02rem] font-extrabold">
          {plural(swaps.length, "swap")}
        </b>
        <Gain n={total} unit=" pts" />
      </div>
      <ul>
        {swaps.map((s) => {
          const reason = swapReason(s.player_out);
          const lock = locksToday([s.player_in.kickoff_at, s.player_out?.kickoff_at]);
          return (
            <li key={`${s.slot}-${s.player_in.player_id}`} className="flex items-center gap-2.5 px-3 py-2">
              <Avatar p={s.player_in} />
              <div className="min-w-0 flex-1 text-[0.92rem]">
                <span className="font-extrabold text-good" aria-hidden>
                  ▲
                </span>{" "}
                <b>{lastName(s.player_in.name)}</b> for{" "}
                {s.player_out ? (
                  <s className="text-ink-lo">{lastName(s.player_out.name)}</s>
                ) : (
                  <span className="text-ink-lo">an empty {s.slot}</span>
                )}
                {reason && <span className="block text-[0.78rem] text-ink-lo">{reason}</span>}
              </div>
              {lock && <TimeTag>locks {timeLabel(lock)}</TimeTag>}
              <Gain n={s.gain} />
            </li>
          );
        })}
      </ul>
      <Link
        href="/lineup"
        className="mx-3 mb-3 mt-1.5 flex min-h-12 items-center justify-center rounded-md bg-brand font-extrabold text-on-brand hover:brightness-105"
      >
        Fix my lineup
      </Link>
    </Card>
  );
}

function Row({
  lead,
  title,
  sub,
  end,
  href,
}: {
  lead: React.ReactNode;
  title: React.ReactNode;
  sub?: React.ReactNode;
  end?: React.ReactNode;
  href?: string;
}) {
  const body = (
    <>
      {lead}
      <div className="min-w-0 flex-1">
        <b className="block text-[0.95rem] font-bold leading-tight">{title}</b>
        {sub && <span className="mt-px block text-[0.8rem] leading-snug text-ink-lo">{sub}</span>}
      </div>
      {end}
      {href && <ChevronRight className="size-4 shrink-0 text-ink-lo" aria-hidden />}
    </>
  );
  const cls = "flex min-h-[58px] items-center gap-3 px-3 py-2.5";
  return (
    <li className="border-line [&+&]:border-t">
      {href ? (
        <Link href={href} className={cn(cls, "hover:bg-overlay")}>
          {body}
        </Link>
      ) : (
        <div className={cls}>{body}</div>
      )}
    </li>
  );
}

function List({ children }: { children: React.ReactNode }) {
  return (
    <Card className="overflow-hidden p-0">
      <ul>{children}</ul>
    </Card>
  );
}

function Icon({ icon: I }: { icon: LucideIcon }) {
  return (
    <span className="grid size-[38px] shrink-0 place-items-center rounded-lg bg-overlay text-ink-lo">
      <I className="size-[19px]" aria-hidden />
    </span>
  );
}

export function QuestionableRows({ plans }: { plans: Schemas["QuestionablePlanOut"][] }) {
  return (
    <List>
      {plans.map((q) => (
        <Row
          key={q.player.player_id}
          lead={<Avatar p={q.player} />}
          title={questionableTitle(q)}
          sub={q.advice}
          end={q.status_due ? <TimeTag>{timeLabel(q.status_due)}</TimeTag> : undefined}
          href="/lineup"
        />
      ))}
    </List>
  );
}

export function ImproveRows({
  waiver,
  trade,
}: {
  waiver: Schemas["WaiverPlayer"] | null | undefined;
  trade: Schemas["TradeIdeaOut"] | null | undefined;
}) {
  const names = (ps: Schemas["PlayerRef"][]) => ps.map((p) => lastName(p.name)).join(" + ");
  return (
    <List>
      {waiver && (
        <Row
          lead={<Avatar p={waiver.player} />}
          title={`${waiver.player.name} ${waiver.status === "free_agent" ? "is a free agent" : "is on waivers"}`}
          sub={waiverSub(waiver)}
          href="/waivers"
        />
      )}
      {trade && (
        <Row
          lead={<Icon icon={ArrowLeftRight} />}
          title={`Give ${names(trade.gives)}, get ${names(trade.gets)}`}
          sub={tradeSub(trade)}
          href="/trades"
        />
      )}
    </List>
  );
}

export function NewsRows({ news }: { news: Schemas["HomeNewsItem"][] }) {
  return (
    <List>
      {news.map((n) => (
        <Row
          key={`${n.player.player_id}-${n.published}`}
          lead={<Avatar p={n.player} />}
          title={n.headline}
          sub={newsSub(n.player, n.published)}
        />
      ))}
    </List>
  );
}

export function SetCard({ week }: { week: number | null }) {
  return (
    <Card className="flex flex-col items-center gap-1.5 px-4 py-6 text-center">
      <span className="grid size-[52px] place-items-center rounded-full border-[2.5px] border-good text-good">
        <Check className="size-[26px]" strokeWidth={2.6} aria-hidden />
      </span>
      <h4 className="font-display text-[1.15rem] font-extrabold">
        You&apos;re set{week ? ` for Week ${week}` : ""}
      </h4>
      <p className="text-[0.86rem] text-ink-lo">Your lineup is the best it can be.</p>
    </Card>
  );
}

const RESULT = { won: "good", lost: "bad", tied: "final" } as const;

export function RecapCard({ recap, record }: { recap: Schemas["HomeRecap"]; record: string | null }) {
  const line = recapLine(recap);
  return (
    <Card className="flex items-center gap-3 p-3">
      <Chip tone={RESULT[recap.result]} className="py-0.5 font-display text-[0.8rem] font-black uppercase">
        {recap.result}
      </Chip>
      <div className="min-w-0 flex-1">
        <b className="nums block text-[0.95rem] font-bold">
          Week {recap.week}: {f1(recap.my_score)} to {f1(recap.opponent_score)}
        </b>
        <span className="block text-[0.8rem] text-ink-lo">
          {[line, record && `Now ${record}`].filter(Boolean).join(". ")}
          {(line || record) && "."}
        </span>
      </div>
    </Card>
  );
}

const DOT = { good: "bg-good", warn: "bg-warn", bad: "bg-bad" } as const;

export function OtherLeagues({
  leagues,
  onOpen,
}: {
  leagues: Schemas["HomeLeague"][];
  onOpen: (id: number) => void;
}) {
  return (
    <List>
      {leagues.map((l) => {
        const { text, tone } = otherLeagueLine(l);
        return (
          <li key={l.league_id} className="border-line [&+&]:border-t">
            <button
              type="button"
              onClick={() => onOpen(l.league_id)}
              className="flex min-h-[52px] w-full items-center gap-2.5 p-3 text-left hover:bg-overlay"
            >
              <span className={cn("size-2 shrink-0 rounded-full", DOT[tone])} aria-hidden />
              <span className="min-w-0 flex-1">
                <b className="block text-[0.95rem] font-bold">{l.name}</b>
                <span className="block text-[0.8rem] text-ink-lo">{text}</span>
              </span>
              <ChevronRight className="size-4 shrink-0 text-ink-lo" aria-hidden />
            </button>
          </li>
        );
      })}
    </List>
  );
}
