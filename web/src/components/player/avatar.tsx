"use client";

import Image from "next/image";
import { useState } from "react";

import { cn } from "@/lib/cn";
import { initials } from "@/lib/format";
import { slotBg, slotLabel } from "@/lib/positions";
import { teamColor, tint } from "@/lib/teams";

/**
 * Headshot on a flat tint of the team color, slot tag pinned bottom-left (ADR-032).
 * Images go through the Next.js image cache (ADR-037); any failure shows initials.
 */
export function PlayerAvatar({
  name,
  team,
  position,
  imageUrl,
  slot,
  size = 46,
  mirror = false,
  onBrand = false,
}: {
  name: string;
  team: string | null;
  position: string | null;
  imageUrl: string | null;
  slot?: string;
  size?: number;
  mirror?: boolean;
  /** On a Volt card: a plain surface disc, since a team tint over Volt muddies the initials. */
  onBrand?: boolean;
}) {
  const [failed, setFailed] = useState(false);
  const color = teamColor(team);
  const isLogo = position === "DEF";
  return (
    <span className="relative inline-block shrink-0">
      <span
        className="relative grid place-items-center overflow-hidden rounded-full"
        style={{
          width: size,
          height: size,
          background: onBrand ? "var(--raised)" : tint(color, 0.25),
          boxShadow: `inset 0 0 0 1.5px ${onBrand ? color : tint(color, 0.4)}`,
        }}
      >
        {imageUrl && !failed ? (
          <Image
            src={imageUrl}
            alt=""
            width={isLogo ? Math.round(size * 0.72) : size * 2}
            height={isLogo ? Math.round(size * 0.72) : Math.round(size * 1.46)}
            sizes={`${size}px`}
            onError={() => setFailed(true)}
            className={cn(
              isLogo
                ? "object-contain"
                : "absolute bottom-0 left-1/2 h-[92%] w-auto max-w-none -translate-x-1/2",
            )}
          />
        ) : (
          <span
            className="font-display font-extrabold text-ink"
            style={{ fontSize: Math.round(size * 0.34) }}
          >
            {isLogo ? (team ?? "?") : initials(name)}
          </span>
        )}
      </span>
      {slot && <SlotTag slot={slot} mirror={mirror} />}
    </span>
  );
}

/** The slot, pinned to the bottom corner of the avatar (or of an empty spot's circle). */
export function SlotTag({ slot, mirror = false }: { slot: string; mirror?: boolean }) {
  return (
    <span
      className={cn(
        "absolute -bottom-1 rounded-md px-1 text-[0.58rem] font-black leading-[1.15rem] text-[#0b1016]",
        mirror ? "-right-1" : "-left-1",
        slotBg(slot),
      )}
    >
      {slotLabel(slot)}
    </span>
  );
}
