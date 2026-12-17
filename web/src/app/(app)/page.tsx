"use client";

/**
 * Home: "do I need to do anything?" (ADR-118 to ADR-122). Always the current week, so no week
 * switcher. One request (GET /api/v1/home) covers every league; the chosen league fills the
 * page and the rest are listed under "Other leagues".
 */
import {
  HomeGauges,
  ImproveRows,
  NewsRows,
  OtherLeagues,
  QuestionableRows,
  RecapCard,
  SetCard,
  SwapCard,
} from "@/components/home";
import { useLeague } from "@/components/league-context";
import { Gate } from "@/components/screen";
import { ScreenSkeleton } from "@/components/ui/primitives";
import { ApiError, type Schemas } from "@/lib/api/client";
import { useHome } from "@/lib/api/queries";
import { phoneOrder, type SectionKey } from "@/lib/home";

export default function HomePage() {
  const { leagueId, setLeagueId } = useLeague();
  const home = useHome();
  const mine = home.data?.leagues.find((l) => l.league_id === leagueId);
  // A league that can't be shown (expired ESPN login, no team chosen, first sync) gets the same
  // designed state every other screen shows for it.
  const query = {
    isLoading: home.isLoading,
    dataUpdatedAt: home.dataUpdatedAt,
    refetch: home.refetch,
    data: mine?.problem ? undefined : mine,
    error: mine?.problem ? new ApiError(409, mine.problem, "") : home.error,
  };

  return (
    <>
      <h1 className="page-title mt-1 min-h-8">Home</h1>
      {home.data && !mine && !home.isFetching ? (
        <ScreenSkeleton />
      ) : (
        <Gate query={query}>
          {(l) => (
            <HomeSections
              league={l}
              others={home.data!.leagues.filter((o) => o.league_id !== l.league_id)}
              recapDay={home.data!.recap_day}
              onOpen={(id) => {
                setLeagueId(id);
                window.scrollTo({ top: 0 });
              }}
            />
          )}
        </Gate>
      )}
    </>
  );
}

function Label({ children }: { children: React.ReactNode }) {
  return <h2 className="eyebrow mt-2">{children}</h2>;
}

function HomeSections({
  league: l,
  others,
  recapDay,
  onOpen,
}: {
  league: Schemas["HomeLeague"];
  others: Schemas["HomeLeague"][];
  recapDay: boolean;
  onOpen: (id: number) => void;
}) {
  const g = l.gauges;
  const record = g ? `${g.wins}–${g.losses}${g.ties ? `–${g.ties}` : ""}` : null;
  const order = phoneOrder({ recapDay, otherUrgent: others.some((o) => o.due_today) });

  const sections: Record<SectionKey, React.ReactNode> = {
    gauges: g && (
      <section aria-label={`${l.name} at a glance`}>
        <Label>{l.name}</Label>
        <HomeGauges data={g} />
      </section>
    ),
    now:
      l.swaps.length || l.questionable.length ? (
        <section className="flex flex-col gap-2">
          <Label>Before kickoff</Label>
          {l.swaps.length > 0 && <SwapCard swaps={l.swaps} total={l.swaps_gain} />}
          {l.questionable.length > 0 && <QuestionableRows plans={l.questionable} />}
        </section>
      ) : g?.lineup_best != null ? (
        <SetCard week={l.week} />
      ) : null,
    improve: (l.waiver || l.trade) && (
      <section>
        <Label>Improve your team</Label>
        <ImproveRows waiver={l.waiver} trade={l.trade} />
      </section>
    ),
    news: l.news.length > 0 && (
      <section>
        <Label>News on your players</Label>
        <NewsRows news={l.news} />
      </section>
    ),
    recap: l.recap && (
      <section>
        <Label>Last week</Label>
        <RecapCard recap={l.recap} record={record} />
      </section>
    ),
    others: others.length > 0 && (
      <section>
        <Label>Other leagues</Label>
        <OtherLeagues leagues={others} onOpen={onOpen} />
      </section>
    ),
  };

  // Phone: one column in the day's order (ADR-121). Desktop: two columns that start level;
  // the left holds what to do, the right what to read.
  const place = (key: SectionKey) =>
    sections[key] ? (
      <div key={key} className="order-(--o) lg:order-none" style={{ "--o": order.indexOf(key) } as React.CSSProperties}>
        {sections[key]}
      </div>
    ) : null;
  return (
    <div className="flex flex-col gap-4 lg:grid lg:grid-cols-[minmax(0,640px)_320px] lg:items-start lg:gap-6">
      <div className="contents lg:flex lg:flex-col lg:gap-4">
        {(["gauges", "now", "improve"] as const).map(place)}
      </div>
      <div className="contents lg:flex lg:flex-col lg:gap-4">
        {(["others", "news", "recap"] as const).map(place)}
      </div>
    </div>
  );
}
