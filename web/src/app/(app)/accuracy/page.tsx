"use client";

import { AccuracyPosters } from "@/components/accuracy";
import { useLeague } from "@/components/league-context";
import { Gate, TitleRow } from "@/components/screen";
import { rebuiltNote } from "@/lib/accuracy";
import { useAccuracy } from "@/lib/api/queries";

export default function AccuracyPage() {
  const { leagueId } = useLeague();
  const accuracy = useAccuracy(leagueId);
  return (
    <Gate query={accuracy}>
      {(a) => {
        const rebuilt = rebuiltNote(a.rebuilt_weeks);
        return (
          <div>
            <TitleRow title={a.season_over ? "Your season in review" : "Accuracy"} />
            {a.filling_in && (
              <p role="status" className="mt-2 text-ink-mid">
                We&apos;re still working out this season&apos;s earlier weeks. They&apos;ll show up here in a few
                minutes.
              </p>
            )}
            <AccuracyPosters a={a} />
            {rebuilt && <p className="mt-3.5 text-[0.84rem] text-ink-lo">{rebuilt}</p>}
          </div>
        );
      }}
    </Gate>
  );
}
