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
import { Section } from "@/components/ui/primitives";
import { ApiError, type Schemas } from "@/lib/api/client";
import { useHome } from "@/lib/api/queries";
import { leagueHeading, phoneOrder, record, type SectionKey } from "@/lib/home";

export default function HomePage() {
  const { leagueId, setLeagueId } = useLeague();
  const home = useHome();
  const mine = home.data?.leagues.find((l) => l.league_id === leagueId);
  // A league the last fetch didn't include (followed since) asks for a retry; one that can't be
  // shown gets the same designed state every other screen shows for it.
  const missing = home.data != null && leagueId != null && !mine && !home.isFetching;
  const error = mine?.problem
    ? new ApiError(409, mine.problem, mine.problem_detail ?? "This league can't be shown right now.")
    : missing
      ? new ApiError(404, "home_missing", "This league isn't on Home yet.")
      : home.error;
  const query = {
    isLoading: home.isLoading,
    dataUpdatedAt: home.dataUpdatedAt,
    refetch: home.refetch,
    data: mine?.problem ? undefined : mine,
    error,
  };

  return (
    <>
      <h1 className="page-title mt-1 min-h-8">Home</h1>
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
    </>
  );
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
  const order = phoneOrder({ recapDay, otherUrgent: others.some((o) => o.due_today) });

  const sections: Record<SectionKey, React.ReactNode> = {
    gauges: g && (
      <Section title={leagueHeading(l.name, g.odds)}>
        <HomeGauges data={g} />
      </Section>
    ),
    now:
      l.swaps.length || l.questionable.length ? (
        <Section title="Before kickoff" className="flex flex-col gap-2">
          {l.swaps.length > 0 && <SwapCard swaps={l.swaps} />}
          {l.questionable.length > 0 && <QuestionableRows plans={l.questionable} />}
        </Section>
      ) : g?.lineup_best != null ? (
        <SetCard week={l.week} />
      ) : null,
    improve: (l.waiver || l.trade) && (
      <Section title="Improve your team">
        <ImproveRows waiver={l.waiver} trade={l.trade} />
      </Section>
    ),
    news: l.news.length > 0 && (
      <Section title="News on your players">
        <NewsRows news={l.news} />
      </Section>
    ),
    recap: l.recap && (
      <Section title="Last week">
        <RecapCard recap={l.recap} record={g ? record(g) : null} />
      </Section>
    ),
    others: others.length > 0 && (
      <Section title="Other leagues">
        <OtherLeagues leagues={others} onOpen={onOpen} />
      </Section>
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
    <div className="flex flex-col gap-4 lg:grid lg:grid-cols-[minmax(0,1fr)_380px] lg:items-start lg:gap-8">
      <div className="contents lg:flex lg:flex-col lg:gap-4">
        {(["gauges", "now", "improve"] as const).map(place)}
      </div>
      <div className="contents lg:flex lg:flex-col lg:gap-4">
        {(["others", "news", "recap"] as const).map(place)}
      </div>
    </div>
  );
}
