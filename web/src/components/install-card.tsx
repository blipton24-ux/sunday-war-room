"use client";

import { Check } from "lucide-react";
import { useCallback, useState } from "react";

import { useInstall } from "@/components/install-provider";
import { useIsDesktop } from "@/components/player/player-sheet";
import { InstallSteps } from "@/components/settings/install-steps";
import { ListCard, ROW, SECONDARY, VOLT } from "@/components/settings/parts";
import { Logo } from "@/components/shell/logo";
import { useToast } from "@/components/ui/toast";
import { cn } from "@/lib/cn";

/**
 * Settings: install No Huddle to the home screen (the PWA, ADR-010). One button where the browser
 * can install, otherwise the steps for it. `quiet` keeps the button off Volt while ESPN's
 * Reconnect is the thing to do: one Volt button per screen.
 */
export function InstallCard({ quiet = false }: { quiet?: boolean }) {
  const { state, install } = useInstall();
  const toast = useToast();
  const desktop = useIsDesktop();
  const [steps, setSteps] = useState(false);
  const close = useCallback(() => setSteps(false), []);

  if (state === "installed") {
    return (
      <ListCard>
        <div className={ROW}>
          <Check aria-hidden className="size-[18px] shrink-0 text-good" />
          <span className="font-bold">App installed</span>
        </div>
      </ListCard>
    );
  }
  const prompt = state === "can-prompt";
  return (
    <ListCard>
      <div className="@container flex flex-wrap items-center gap-3 p-3">
        <Logo size={48} />
        <span className="min-w-0 flex-1">
          <span className="block font-display text-[1.05rem] font-extrabold leading-tight">No Huddle app</span>
          <span className="block text-[0.8rem] text-ink-lo">
            {desktop ? "Full screen, in its own window." : "Full screen, from your home screen."}
          </span>
        </span>
        <button
          type="button"
          className={cn(quiet ? SECONDARY : VOLT, "basis-full lg:@sm:min-w-24 lg:@sm:basis-auto")}
          {...(!prompt && { "aria-haspopup": "dialog" })}
          onClick={async () => {
            if (!prompt) return setSteps(true);
            const outcome = await install();
            if (outcome === "accepted") toast("Installed. Look for it on your home screen.");
          }}
        >
          {prompt ? "Install" : "Show steps"}
        </button>
      </div>
      {steps && <InstallSteps ios={state === "ios"} desktop={desktop} onClose={close} />}
    </ListCard>
  );
}
