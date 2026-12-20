/**
 * Waivers parts (P6, ADR-143): the Volt call card for the best add, and the two lists with
 * Scores and Adds columns. Words come from `lib/waivers.ts`.
 */
import { Check, ExternalLink } from "lucide-react";

import { PlayerAvatar } from "@/components/player/avatar";
import { PlayerPanel, PlayerSheet } from "@/components/player/player-sheet";
import { Card } from "@/components/ui/primitives";
import type { Schemas } from "@/lib/api/client";
import { usePlayerProjection } from "@/lib/api/queries";
import { cn } from "@/lib/cn";
import { f1, signed } from "@/lib/format";
import { ordinal } from "@/lib/home";
import { actionLabel, bidText, lineFromRef, rankText, rowLine, statusText } from "@/lib/waivers";

type Row = Schemas["WaiverPlayer"];
type Waivers = Schemas["WaiversOut"];

const Avatar = ({ r, onBrand = false }: { r: Row; onBrand?: boolean }) => (
  <PlayerAvatar
    onBrand={onBrand}
    name={r.player.name}
    team={r.player.nfl_team}
    position={r.player.position}
    imageUrl={r.player.headshot_url}
    size={40}
  />
);

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0 pl-2.5 first:pl-0 [&+&]:border-l-[1.5px] [&+&]:border-on-brand/20">
      <small className="block text-[0.72rem] font-bold opacity-75">{label}</small>
      <b className="nums font-display text-base font-extrabold">{value}</b>
    </div>
  );
}

/** The best lineup add as one Volt card, with the button that opens the platform (ADR-140, ADR-143). */
export function CallCard({
  row,
  w,
  platform,
  href,
  ranked,
  selected,
  onOpen,
}: {
  row: Row;
  w: Waivers;
  /** His Rankings line (rank and value), when Rankings lists him. */
  ranked?: Schemas["RankedPlayer"];
  platform: string;
  href: string | null;
  /** Desktop: whether this player is the one shown on the right. Undefined on a phone. */
  selected?: boolean;
  onOpen: (r: Row) => void;
}) {
  const p = row.player;
  const first =
    w.waiver_kind === "faab"
      ? { label: "Bid", value: bidText(row) ?? "$0" }
      : w.my_waiver_position
        ? { label: "Your claim", value: ordinal(w.my_waiver_position) }
        : null;
  const third =
    row.over_last_starter != null ? { label: "Over last starter", value: signed(row.over_last_starter) } : null;
  return (
    <section aria-label="Best add" className="rounded-[10px] bg-brand p-3.5 pb-3 text-on-brand">
      <div className="flex justify-between gap-2 text-[0.8rem] font-bold">
        <span>{row.section === "bench" ? "Best add, upgrades your bench" : "Best add"}</span>
        <span className="opacity-75">{statusText(row)}</span>
      </div>
      <button
        type="button"
        onClick={() => onOpen(row)}
        aria-haspopup={selected === undefined ? "dialog" : undefined}
        aria-current={selected || undefined}
        className="my-1 flex min-h-11 w-full items-center gap-3 rounded-md py-2 text-left"
      >
        <Avatar r={row} onBrand />
        <span className="min-w-0 flex-1">
          <span className="block font-display text-[1.35rem] font-extrabold leading-none tracking-tight">{p.name}</span>
          <span className="mt-1 block text-[0.84rem] font-semibold opacity-75">
            {rankText(p.position, ranked?.position_rank)}, {p.nfl_team ?? "free agent"}.
            {row.drop
              ? row.section === "bench" && row.drop_points_per_week != null
                ? ` Replaces ${row.drop.name} (${f1(row.drop_points_per_week)}).`
                : ` Drop ${row.drop.name}.`
              : ""}
          </span>
        </span>
        <span className="block text-right font-display font-black leading-none">
          <span className="nums block text-[1.75rem] tracking-tight">+{f1(row.gain_per_week)}</span>
          <small className="text-[0.7rem] font-bold opacity-70">a week</small>
        </span>
      </button>
      <div
        className={cn(
          "grid border-t-[1.5px] border-on-brand/20 pt-2",
          ranked?.value != null ? "grid-cols-4" : "grid-cols-3",
        )}
      >
        {first && <Fact {...first} />}
        <Fact label="He scores" value={f1(row.points_per_week)} />
        {third && <Fact {...third} />}
        {ranked?.value != null && <Fact label="Value" value={String(ranked.value)} />}
      </div>
      {href ? (
        <a
          href={href}
          target="_blank"
          rel="noreferrer"
          className="mt-3 flex min-h-11 items-center justify-center gap-1.5 rounded-md bg-on-brand font-extrabold text-brand hover:brightness-110"
        >
          {actionLabel(row, platform)}
          <ExternalLink className="size-3.5" aria-hidden />
        </a>
      ) : (
        <p className="mt-3 text-[0.84rem] font-semibold">Make the move in your fantasy app.</p>
      )}
    </section>
  );
}

type Ranks = Map<number, Schemas["RankedPlayer"]>;

/**
 * One section: a header naming the number columns, then a row per player (at most 3, ADR-145).
 * Each row opens his sheet, and has its own compact Add button to the platform.
 */
export function WaiverRows({
  title,
  rows,
  empty,
  ranks,
  platform,
  href,
  selected,
  onOpen,
}: {
  title: string;
  rows: Row[];
  empty?: string;
  ranks: Ranks;
  platform: string;
  href: string | null;
  /** Desktop: the id of the player shown on the right. Undefined on a phone. */
  selected?: number;
  onOpen: (r: Row) => void;
}) {
  if (rows.length === 0 && !empty) return null;
  // The row's number columns and the Add button; the header uses the same widths so they line up.
  // Narrow phones drop the avatar so the name keeps its room.
  const head = "text-right text-[0.72rem] font-bold text-ink-lo";
  return (
    <section aria-label={title} className="mt-5">
      <div className="mb-1.5 grid grid-cols-[1fr_38px_42px_34px_48px] items-end gap-x-1.5 pr-2">
        <h3 className={cn("font-display text-[0.98rem] font-extrabold", rows.length === 0 && "col-span-full")}>
          {title}
        </h3>
        {rows.length > 0 && (
          <>
            <span className={head}>Scores</span>
            <span className={head}>Adds</span>
            <span className={head}>Value</span>
            <span />
          </>
        )}
      </div>
      <Card className="overflow-hidden p-0">
        {rows.length === 0 ? (
          <p className="p-3 text-[0.88rem] text-ink-lo">{empty}</p>
        ) : (
          <ul>
            {rows.map((r) => {
              const ranked = ranks.get(r.player.player_id);
              const action = actionLabel(r, platform);
              return (
                <li
                  key={r.player.player_id}
                  className={cn(
                    "flex items-center gap-x-1.5 border-line pr-2 [&+&]:border-t",
                    selected === r.player.player_id && "bg-overlay shadow-[inset_3px_0_0_var(--ink-hi)]",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => onOpen(r)}
                    aria-haspopup={selected === undefined ? "dialog" : undefined}
                    aria-current={selected === r.player.player_id || undefined}
                    className="grid min-h-[60px] min-w-0 flex-1 grid-cols-[1fr_38px_42px_34px] items-center gap-x-1.5 py-2.5 pl-3 text-left min-[480px]:grid-cols-[40px_1fr_38px_42px_34px]"
                  >
                    <span className="mr-1 hidden min-[480px]:block">
                      <Avatar r={r} />
                    </span>
                    <span className="min-w-0">
                      <b className="block text-[0.95rem] font-bold leading-tight">
                        {r.player.name}
                        <span className="nums ml-1.5 whitespace-nowrap text-[0.8rem] font-semibold text-ink-lo">
                          {rankText(r.player.position, ranked?.position_rank)}
                        </span>
                      </b>
                      <span className="mt-0.5 block text-[0.82rem] leading-snug text-ink-lo">{rowLine(r)}</span>
                    </span>
                    <span className="nums text-right text-[0.92rem] font-bold text-ink-mid">
                      {f1(r.points_per_week)}
                    </span>
                    <span className="nums text-right font-extrabold text-good">+{f1(r.gain_per_week)}</span>
                    <span className="nums text-right text-[0.92rem] font-bold text-ink-mid">
                      {ranked?.value ?? "–"}
                    </span>
                  </button>
                  {href ? (
                    <a
                      href={href}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`${action}: ${r.player.name}`}
                      className="grid h-11 w-12 shrink-0 place-items-center rounded-md border border-line text-[0.8rem] font-bold text-ink hover:bg-overlay"
                    >
                      {action.split(" ")[0]}
                    </a>
                  ) : (
                    <span className="w-12 shrink-0" />
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </section>
  );
}

export function TeamSet({ week }: { week: boolean }) {
  return (
    <Card className="flex flex-col items-center gap-1.5 px-4 py-6 text-center">
      <span className="grid size-[52px] place-items-center rounded-full border-[2.5px] border-good text-good">
        <Check className="size-[26px]" strokeWidth={2.6} aria-hidden />
      </span>
      <h2 className="font-display text-[1.15rem] font-extrabold">Your team is set</h2>
      <p className="text-[0.86rem] text-ink-lo">
        No free agent adds half a point a week to your lineup or a point to your bench
        {week ? " this week" : ""}. Check again after the games.
      </p>
    </Card>
  );
}

/**
 * The player sheet for a waiver player (ADR-143). The projection endpoint returns the full
 * player line for any player, free agents included; until it loads the sheet shows what the
 * row already knows.
 */
function useWaiverLine(player: Row["player"], leagueId: number, week: number) {
  const detail = usePlayerProjection(player.player_id, leagueId, week, true);
  return detail.data?.player ?? lineFromRef(player);
}

export function WaiverSheet({
  player,
  leagueId,
  week,
  onClose,
}: {
  player: Row["player"];
  leagueId: number;
  week: number;
  onClose: () => void;
}) {
  return (
    <PlayerSheet player={useWaiverLine(player, leagueId, week)} leagueId={leagueId} week={week} onClose={onClose} />
  );
}

export function WaiverPanel({ player, leagueId, week }: { player: Row["player"]; leagueId: number; week: number }) {
  return <PlayerPanel player={useWaiverLine(player, leagueId, week)} leagueId={leagueId} week={week} />;
}
