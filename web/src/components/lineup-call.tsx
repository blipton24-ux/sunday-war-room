"use client";

/**
 * The top of the Lineup screen (ADR-123..128, spec docs/Specs/Lineup-Screen.md): the Volt call
 * card, or "You're set", or the finished week's result; then the Questionable advice.
 */
import { Check, ExternalLink } from "lucide-react";

import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import { f1, lastName, pct } from "@/lib/format";
import { stillToPlay } from "@/lib/insights";
import { callLines, swapReason, type WeekResult } from "@/lib/lineup-call";
import { slotLabel } from "@/lib/positions";

import { PlayerAvatar } from "./player/avatar";
import { VerdictTag } from "./player/player-row";

type Lineup = Schemas["LineupOut"];

/** The call: one line per swap with its slot, the reason, and the move it needs (ADR-128). */
export function CallCard({
  lineup,
  link,
  checking,
  onOpen,
}: {
  lineup: Lineup;
  link: { label: string; href: string } | null;
  /** True while the league refresh runs after the user came back from the platform (ADR-124). */
  checking: boolean;
  onOpen: () => void;
}) {
  const { lines, moves } = callLines(lineup);
  const total = lines.reduce((s, l) => s + l.swap.gain, 0);
  const now = lineup.win_probability_current;
  const best = lineup.win_probability_optimal;
  const dim = checking && "opacity-[.62]";
  return (
    <section aria-label="The call" className="animate-fade-up rounded-[10px] bg-brand p-3.5 text-on-brand">
      {lines.length > 0 && (
        <div className={cn("flex items-baseline justify-between text-[0.84rem] font-bold text-on-brand/80", dim)}>
          The call
          <b className="nums font-extrabold text-on-brand">+{f1(total)} pts</b>
        </div>
      )}
      {lines.map((l, i) => (
        <div
          key={`${l.swap.player_in.player_id}-${l.swap.player_out?.player_id ?? "empty"}`}
          aria-label={l.spoken}
          role="group"
          className={cn("py-2.5", i > 0 && "border-t border-on-brand/15", dim)}
        >
          <div className="flex items-baseline gap-2.5" aria-hidden>
            <span className="relative -top-[3px] min-w-[42px] shrink-0 rounded-sm border-[1.5px] border-on-brand px-1 py-0.5 text-center font-display text-[0.7rem] font-extrabold">
              {slotLabel(l.slot)}
            </span>
            <h3 className="min-w-0 flex-1 font-display text-[1.3rem] font-extrabold leading-[1.18] tracking-[-0.01em]">
              Start {lastName(l.swap.player_in.name)}
              {l.swap.player_out && (
                <>
                  ,{" "}
                  {/* "sit Harvey" wraps as one piece, never leaving the name alone on a line. */}
                  <span className="whitespace-nowrap">
                    sit <s className="font-bold text-on-brand/60 decoration-2">{lastName(l.swap.player_out.name)}</s>
                  </span>
                </>
              )}
              <span className="mt-px block font-sans text-[0.8rem] font-semibold tracking-normal text-on-brand/75">
                {swapReason(l.swap)}
              </span>
            </h3>
            <span className="nums text-[1.05rem] font-extrabold">+{f1(l.swap.gain)}</span>
          </div>
          {l.move && <MoveLine move={l.move} className="ml-[52px] mt-0.5" />}
        </div>
      ))}
      {moves.map((m) => (
        <div key={`move-${m.player.player_id}`} className={cn("border-t border-on-brand/15 py-2.5", lines.length === 0 && "border-t-0 pt-0", dim)}>
          <MoveLine move={m} />
          <p className="mt-1 text-[0.8rem] font-semibold text-on-brand/75">
            If he is ruled out late, more positions can replace him there.
          </p>
        </div>
      ))}
      <div className="mt-1.5 flex min-h-11 items-center gap-3 border-t border-on-brand/15 pt-3">
        {checking ? (
          <p className="flex flex-1 items-center gap-3 text-[0.86rem] text-on-brand/80" role="status">
            <span aria-hidden className="size-4 shrink-0 animate-spin rounded-full border-[2.5px] border-on-brand/25 border-t-on-brand motion-reduce:animate-none" />
            <span>
              <b className="text-on-brand">Checking {platform(link)}…</b> reading your lineup
            </span>
          </p>
        ) : (
          <>
            <p className="nums flex-1 text-[0.86rem] text-on-brand/80">
              {now != null && best != null ? (
                <>
                  Win chance <b className="text-on-brand">{pct(now)} → {pct(best)}</b>
                </>
              ) : (
                <>Make the change in your fantasy app</>
              )}
            </p>
            {link && (
              <a
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                onClick={onOpen}
                className="inline-flex min-h-11 items-center gap-1.5 rounded-md bg-on-brand px-3.5 text-[0.9rem] font-extrabold text-brand"
              >
                {link.label}
                <ExternalLink aria-hidden className="size-4" />
                <span className="sr-only">(opens in a new tab)</span>
              </a>
            )}
          </>
        )}
      </div>
    </section>
  );
}

function platform(link: { label: string } | null): string {
  return link?.label.replace(/^Open /, "") ?? "your league";
}

function MoveLine({ move, className }: { move: Schemas["MoveOut"]; className?: string }) {
  return (
    <div className={cn("flex items-baseline gap-1.5 rounded-md bg-on-brand/[.08] px-2 py-1.5 text-[0.92rem] font-bold", className)}>
      <span aria-hidden>↳</span>
      {/* One text run: flex gaps would otherwise double the spaces between the words. */}
      <span>
        Move <b className="font-extrabold">{lastName(move.player.name)}</b> from {slotLabel(move.from_slot)} to{" "}
        {slotLabel(move.to_slot)}
      </span>
    </div>
  );
}

/** "You're set" (ADR-123): plain, no Volt, a green check. */
export function SetRow({ lineup, live }: { lineup: Lineup; live: number }) {
  const win = lineup.win_probability_current;
  const text =
    live > 0 || lineup.starters.some((p) => p.game_status === "final")
      ? `Nothing left to change. ${plural(stillToPlay(lineup.starters), "starter")} still to play.`
      : `Your best lineup is in. Projected ${f1(lineup.current_points)}${win != null ? ` · win chance ${pct(win)}` : ""}`;
  return (
    <div className="flex min-h-[58px] items-center gap-3 rounded-[10px] bg-raised p-3 shadow-card">
      <span className="grid size-[34px] shrink-0 place-items-center rounded-full border-2 border-good text-good">
        <Check aria-hidden className="block size-[18px]" strokeWidth={2.8} />
      </span>
      <div>
        <b className="block font-display text-[1.02rem] font-extrabold">You&apos;re set</b>
        <span className="nums block text-[0.84rem] text-ink-lo">{text}</span>
      </div>
    </div>
  );
}

function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

/** The finished week's one line (ADR-125). */
export function ResultRow({ result }: { result: WeekResult }) {
  const tone = result.outcome === "WON" ? "text-good" : result.outcome === "LOST" ? "text-bad" : "text-ink-lo";
  const verb = result.outcome === "WON" ? "Won" : result.outcome === "LOST" ? "Lost" : "Tied";
  return (
    <div className="flex items-center gap-3 rounded-[10px] bg-raised p-3 shadow-card">
      {result.outcome && (
        <span className={cn("rounded-sm border-[1.5px] border-current px-1.5 py-0.5 font-display text-[0.8rem] font-black", tone)}>
          {result.outcome}
        </span>
      )}
      <div>
        <b className="block font-display text-[1.02rem] font-extrabold">Final: you scored {f1(result.scored)}</b>
        <span className="block text-[0.84rem] text-ink-lo">
          Projected {f1(result.projected)}
          {result.outcome && result.them != null && (
            <>
              {" "}
              · {verb} {Math.round(result.scored)}–{Math.round(result.them)}
            </>
          )}
        </span>
      </div>
    </div>
  );
}

/** Questionable advice under the call (ADR-082, ADR-123). */
export function QuestionableAdvice({ plans }: { plans: readonly Schemas["QuestionablePlanOut"][] }) {
  if (plans.length === 0) return null;
  return (
    <div className="mt-2 overflow-hidden rounded-[10px] bg-raised shadow-card">
      {plans.map((q, i) => (
        <div key={q.player.player_id} className={cn("flex items-start gap-3 px-3 py-[11px]", i > 0 && "border-t border-line")}>
          <PlayerAvatar
            name={q.player.name}
            team={q.player.nfl_team}
            position={q.player.position}
            imageUrl={q.player.headshot_url}
            slot={q.slot ?? q.player.slot}
          />
          <div className="min-w-0 flex-1">
            <b className="block text-[0.95rem] font-bold">
              {lastName(q.player.name)} is {(q.player.injury_status ?? "questionable").toLowerCase()}
            </b>
            <span className="block text-[0.8rem] text-ink-lo">{q.advice}</span>
          </div>
          {(q.kind === "start_if_active" || q.kind === "decided_start") && <VerdictTag tone="warn" label="CLOSE" />}
        </div>
      ))}
    </div>
  );
}

/** "Not counted: N of your league's scoring rules" under Bench (ADR-125, backlog U-03). */
export function UnscoredLine({ rules }: { rules: readonly string[] }) {
  if (rules.length === 0) return null;
  return (
    <details className="mt-2.5 text-[0.84rem] text-ink-lo">
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between px-0.5">
        Not counted: {rules.length} of your league&apos;s scoring rules
        <span aria-hidden>›</span>
      </summary>
      <p className="px-0.5 pb-2">
        Our projections don&apos;t score these yet, so real points can differ a little: {rules.join(", ")}.
      </p>
    </details>
  );
}
