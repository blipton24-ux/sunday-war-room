"use client";

import { useToast } from "@/components/ui/toast";
import { useSetPreview } from "@/lib/api/queries";

import { ListCard, ROW } from "./parts";

/** Owner only (ADR-081): his Matchup, Lineup and player screens show the unshipped model. */
export function PreviewCard({ on, version, online }: { on: boolean; version: string; online: boolean }) {
  const setPreview = useSetPreview();
  const toast = useToast();
  return (
    <ListCard>
      <div className={ROW}>
        <span className="min-w-0 flex-1">
          <span className="block font-bold">Preview model {version}</span>
          <span className="block text-[0.8rem] text-ink-lo">Only you see it.</span>
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={on}
          aria-label={`Preview model ${version}`}
          aria-busy={setPreview.isPending}
          disabled={setPreview.isPending || !online}
          onClick={async () => {
            // Awaited, so it is still said if you have left Settings.
            try {
              await setPreview.mutateAsync(!on);
            } catch {
              toast("Couldn't switch the preview. Try again.");
            }
          }}
          className="group grid h-11 w-14 shrink-0 place-items-center rounded-md disabled:cursor-not-allowed disabled:opacity-50"
        >
          <span className="relative h-7 w-12 rounded-md border-[1.5px] border-ink-lo bg-high group-aria-checked:border-accent group-aria-checked:bg-brand">
            <span className="absolute left-[3px] top-[3px] size-[19px] rounded-[3px] bg-ink-lo transition-[left] group-aria-checked:left-[23px] group-aria-checked:bg-on-brand" />
          </span>
        </button>
      </div>
    </ListCard>
  );
}
