"use client";

/**
 * Home's parts (ADR-121): gauges, the swap card, item rows, "You're set", the recap card and
 * the other leagues. Words and numbers come from lib/home.ts.
 */
import { ArrowLeftRight, Check, ChevronRight, type LucideIcon } from "lucide-react";
import Link from "next/link";

import { PlayerAvatar } from "@/components/player/avatar";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, kickoffLabel, lastName, timeAgo } from "@/lib/format";
import { gauges, locksToday, otherLeagueLine, recapLine, swapReason, type Gauge } from "@/lib/home";

type Ref = Pick<Schemas["PlayerRef"], "name" | "nfl_team" | "position" | "headshot_url">;

/** "1:00 pm" today, else "Sun 1:00 pm". */
export function timeLabel(iso: string, now: Date = new Date()): string {
  const t = new Date(iso);
  return t.toDateString() === now.toDateString()
    ? t.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })
    : kickoffLabel(iso);
}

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
    <svg viewBox="0 0 96 56" className="h-14 w-24" aria-hidden>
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
          strokeLinecap="round"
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
  return (
    <div className="grid grid-cols-3 gap-1.5 rounded-[10px] bg-raised px-2 py-3 text-center shadow-card">
      {gauges(data).map((g) => (
        <div key={g.title} role="img" aria-label={g.label}>
          <div className="relative mx-auto h-14 w-24">
            <Dial g={g} />
            <b className="stat absolute inset-x-0 bottom-0 text-[1.2rem]">{g.value}</b>
          </div>
          <h4 className="mt-1.5 font-display text-[0.82rem] font-extrabold">{g.title}</h4>
          <p className="whitespace-nowrap text-[0.7rem] leading-tight text-ink-lo">{g.caption}</p>
        </div>
      ))}
    </div>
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
function TimeTag({ children }: { children: React.ReactNode }) {
  return (
    <span className="whitespace-nowrap rounded border border-line px-1.5 text-[0.7rem] font-bold text-ink-lo">
      {children}
    </span>
  );
}

const Gain = ({ n, unit = "" }: { n: number; unit?: string }) => (
  <span className="nums whitespace-nowrap font-extrabold text-good">
    +{f1(n)}
    {unit}
  </span>
);

export function SwapCard({ swaps, total }: { swaps: Schemas["SwapOut"][]; total: number }) {
  return (
    <div className="overflow-hidden rounded-[10px] bg-raised shadow-card">
      <div className="flex items-center gap-2.5 px-3 pb-1 pt-3">
        <b className="flex-1 font-display text-[1.02rem] font-extrabold">
          {swaps.length} swap{swaps.length > 1 ? "s" : ""}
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
    </div>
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

export function List({ children }: { children: React.ReactNode }) {
  return <ul className="overflow-hidden rounded-[10px] bg-raised shadow-card">{children}</ul>;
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
          title={`${lastName(q.player.name)} is ${(q.player.injury_status ?? "questionable").toLowerCase()}`}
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
          sub={
            <>
              +{f1(waiver.gain_per_week)} pts/wk to your lineup
              {waiver.drop && ` · drop ${lastName(waiver.drop.name)}`}
              {waiver.bid_low != null && waiver.bid_high != null && ` · bid $${waiver.bid_low}–${waiver.bid_high}`}
            </>
          }
          href="/waivers"
        />
      )}
      {trade && (
        <Row
          lead={<Icon icon={ArrowLeftRight} />}
          title={`Give ${names(trade.gives)}, get ${names(trade.gets)}`}
          sub={`${trade.other_team_name} · +${f1(trade.my_change_per_week)} pts/wk for you`}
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
          sub={`${n.player.name} · Rotowire, ${timeAgo(n.published)}`}
        />
      ))}
    </List>
  );
}

export function SetCard({ week }: { week: number | null }) {
  return (
    <div className="flex flex-col items-center gap-1.5 rounded-[10px] bg-raised px-4 py-6 text-center shadow-card">
      <span className="grid size-[52px] place-items-center rounded-full border-[2.5px] border-good text-good">
        <Check className="size-[26px]" strokeWidth={2.6} aria-hidden />
      </span>
      <h4 className="font-display text-[1.15rem] font-extrabold">
        You&apos;re set{week ? ` for Week ${week}` : ""}
      </h4>
      <p className="text-[0.86rem] text-ink-lo">Your lineup is the best it can be.</p>
    </div>
  );
}

const RESULT = { won: "text-good", lost: "text-bad", tied: "text-ink-lo" } as const;

export function RecapCard({ recap, record }: { recap: Schemas["HomeRecap"]; record: string | null }) {
  const line = recapLine(recap);
  return (
    <div className="flex items-center gap-3 rounded-[10px] bg-raised p-3 shadow-card">
      <span
        className={cn(
          "rounded border-[1.5px] border-current px-1.5 py-0.5 font-display text-[0.8rem] font-black uppercase",
          RESULT[recap.result],
        )}
      >
        {recap.result}
      </span>
      <div className="min-w-0 flex-1">
        <b className="nums block text-[0.95rem] font-bold">
          Week {recap.week}: {f1(recap.my_score)} to {f1(recap.opponent_score)}
        </b>
        <span className="block text-[0.8rem] text-ink-lo">
          {[line, record && `Now ${record}`].filter(Boolean).join(". ")}
          {(line || record) && "."}
        </span>
      </div>
    </div>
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
        const { text, tone } = otherLeagueLine(l, (iso) => timeLabel(iso));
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
