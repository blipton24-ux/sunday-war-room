"""Home: "do I need to do anything?" across every league (P6, ADR-118 to ADR-122).

The rules at the top are pure (unit-tested in tests/unit/test_home.py); `home_view` gathers
each league from the screens' own services, so Home never disagrees with Lineup, Waivers or
Trades.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, Matchup, RosterEntry, Team, User
from app.errors import ApiError
from app.model.lineup import ELIGIBLE
from app.model.value import starting_slots
from app.schemas import (
    HomeGauges,
    HomeLeague,
    HomeNewsItem,
    HomeOut,
    HomeRecap,
    LineupOut,
    PlayerLine,
    PlayerRef,
    TradeIdeaOut,
    WaiverPlayer,
)
from app.services.credentials import has_working_access
from app.services.trades import _lineup, _season_flags, load_league_trades, trade_suggestions_view
from app.services.views import lineup_view, load_week, player_line
from app.services.waivers import waivers_view

EASTERN = ZoneInfo("America/New_York")  # the NFL's clock: game days and "today"
MIN_GAIN_PER_WEEK = 1.0  # a waiver add or trade idea worth showing on Home (ADR-122)
NEWS_SHOWN = 3


# --------------------------------------------------------------------------- pure rules
def is_recap_day(now: datetime) -> bool:
    """Monday and Tuesday (Eastern): last week and Improve your team go first (ADR-121)."""
    return now.astimezone(EASTERN).weekday() in (0, 1)


def due_today(times: Iterable[datetime | None], now: datetime) -> bool:
    """Any of these times still ahead, on today's Eastern date."""
    today = now.astimezone(EASTERN).date()
    return any(t is not None and t >= now and t.astimezone(EASTERN).date() == today for t in times)


def lineup_slots_best(starting_slots: int, swaps: int) -> int:
    """Starting slots already holding their best player: each swap fixes one slot."""
    return max(starting_slots - swaps, 0)


def standing_place(team_id: int, teams: Mapping[int, tuple[int, int, int, float]]) -> int:
    """1-based place by wins (a tie counts half), then points for. `teams`: id -> (wins,
    losses, ties, points for)."""

    def key(tid: int) -> tuple[float, float]:
        w, _l, t, pf = teams[tid]
        return (-(w + 0.5 * t), -pf)

    return sorted(teams, key=key).index(team_id) + 1


def strength_rank(team_id: int, per_week: Mapping[int, float]) -> int | None:
    """1-based rank of the team's best lineup, rest-of-season points per week (ADR-122)."""
    if team_id not in per_week:
        return None
    return sorted(per_week, key=lambda tid: -per_week[tid]).index(team_id) + 1


def worth_showing(gain_per_week: float | None) -> bool:
    return gain_per_week is not None and gain_per_week >= MIN_GAIN_PER_WEEK


@dataclass(frozen=True)
class StarterResult:
    player_id: int
    slot: str
    position: str
    projected: float  # frozen at kickoff
    actual: float


@dataclass(frozen=True)
class BenchedOption:
    player_id: int
    position: str
    projected: float
    actual: float


@dataclass(frozen=True)
class Call:
    started: int
    over: int
    gain: float


def best_call(starters: Sequence[StarterResult], bench: Sequence[BenchedOption]) -> Call | None:
    """The start that beat its alternative by the most (ADR-122). A starter's alternative is
    the bench player who was projected highest among those eligible for his slot. None when no
    start beat its alternative."""
    best: Call | None = None
    for s in starters:
        options = [b for b in bench if b.position in ELIGIBLE.get(s.slot, frozenset())]
        if not options:
            continue
        alt = max(options, key=lambda b: b.projected)
        gain = round(s.actual - alt.actual, 1)
        if gain > 0 and (best is None or gain > best.gain):
            best = Call(s.player_id, alt.player_id, gain)
    return best


# --------------------------------------------------------------------------- the view
def _ref(ln: PlayerLine) -> PlayerRef:
    return PlayerRef(player_id=ln.player_id, name=ln.name, position=ln.position,
                     nfl_team=ln.nfl_team, headshot_url=ln.headshot_url,
                     injury_status=ln.injury_status)  # fmt: skip


async def home_view(
    db: AsyncSession, user: User, now: datetime, *, preview: bool = False
) -> HomeOut:
    memberships = (
        await db.scalars(
            select(LeagueMembership)
            .where(LeagueMembership.user_id == user.id)
            .order_by(LeagueMembership.id)
        )
    ).all()
    leagues = []
    for m in memberships:
        league = await db.get(League, m.league_id)
        assert league is not None
        leagues.append(await _league_home(db, league, m, now, preview))
    return HomeOut(recap_day=is_recap_day(now), leagues=leagues)


async def _league_home(
    db: AsyncSession, league: League, m: LeagueMembership, now: datetime, preview: bool
) -> HomeLeague:
    out = HomeLeague(league_id=league.id, name=league.name, week=league.current_week)
    if not await has_working_access(db, m):
        out.problem = "credentials_expired"
        return out
    try:
        lineup = await lineup_view(db, league, m, None, preview=preview)
    except ApiError as e:  # not synced yet, or no team chosen
        out.problem = e.code
        return out
    assert m.my_team_id is not None

    out.swaps = lineup.swaps
    out.swaps_gain = round(sum(s.gain for s in lineup.swaps), 1)
    out.questionable = lineup.questionable
    out.news = _news(lineup)
    out.gauges = await _gauges(db, league, m.my_team_id, lineup)
    out.waiver = await _waiver(db, league, m, now)
    out.trade = await _trade(db, league, m, lineup.week)
    out.recap = await _recap(db, league, m.my_team_id, lineup.week)
    times: list[datetime | None] = []
    for s in lineup.swaps:
        times += [s.player_in.kickoff_at, s.player_out.kickoff_at if s.player_out else None]
    times += [q.status_due for q in lineup.questionable]
    out.due_today = due_today(times, now)
    out.to_do = (1 if lineup.swaps else 0) + len(lineup.questionable) + (out.waiver is not None)
    out.to_do += out.trade is not None
    return out


def _news(lineup: LineupOut) -> list[HomeNewsItem]:
    """This week's notes on the manager's players, newest first; questionable players are
    already on Home with their own advice."""
    skip = {q.player.player_id for q in lineup.questionable}
    items = [
        HomeNewsItem(player=_ref(ln), headline=ln.news.headline, published=ln.news.published)
        for ln in [*lineup.starters, *lineup.bench]
        if ln.news is not None and ln.news.this_week and ln.player_id not in skip
    ]
    return sorted(items, key=lambda n: n.published, reverse=True)[:NEWS_SHOWN]


async def _gauges(db: AsyncSession, league: League, my_id: int, lineup: LineupOut) -> HomeGauges:
    slots = len(starting_slots(league.roster_slots))
    teams = {t.id: t for t in await db.scalars(select(Team).where(Team.league_id == league.id))}
    points_for = {tid: 0.0 for tid in teams}
    for r in await db.scalars(
        select(Matchup).where(Matchup.league_id == league.id, Matchup.week < lineup.week)
    ):
        if r.home_team_id in points_for and r.home_score is not None:
            points_for[r.home_team_id] += r.home_score
        if r.away_team_id in points_for and r.away_score is not None:
            points_for[r.away_team_id] += r.away_score
    record = {tid: (t.wins, t.losses, t.ties, points_for[tid]) for tid, t in teams.items()}

    ctx = await load_league_trades(db, league)
    per_week = (
        {tid: sum(s.points_per_week for s in _lineup(ctx, ctx.roster(tid))) for tid in teams}
        if ctx.points
        else {}
    )
    me = teams[my_id]
    return HomeGauges(
        lineup_best=lineup_slots_best(slots, len(lineup.swaps)) if lineup.starters else None,
        lineup_slots=slots,
        strength_rank=strength_rank(my_id, per_week),
        teams=len(teams),
        wins=me.wins,
        losses=me.losses,
        ties=me.ties,
        place=standing_place(my_id, record),
        playoff_teams=(league.season_rules or {}).get("playoff_teams"),
    )


async def _waiver(
    db: AsyncSession, league: League, m: LeagueMembership, now: datetime
) -> WaiverPlayer | None:
    w = await waivers_view(db, league, m, "ros", now=now)
    top = w.players[0] if w.ready and w.players else None
    return top if top is not None and worth_showing(top.gain_per_week) else None


async def _trade(
    db: AsyncSession, league: League, m: LeagueMembership, week: int
) -> TradeIdeaOut | None:
    allowed, _deadline, passed = _season_flags(league, week)
    if not allowed or passed:
        return None
    ideas = await trade_suggestions_view(db, league, m, MIN_GAIN_PER_WEEK)
    return next((i for i in ideas.ideas if worth_showing(i.my_change_per_week)), None)


async def _recap(db: AsyncSession, league: League, my_id: int, week: int) -> HomeRecap | None:
    last = week - 1
    if last < 1:
        return None
    row = await db.scalar(
        select(Matchup).where(
            Matchup.league_id == league.id,
            Matchup.week == last,
            or_(Matchup.home_team_id == my_id, Matchup.away_team_id == my_id),
        )
    )
    if row is None or row.away_team_id is None or row.home_score is None or row.away_score is None:
        return None
    home = row.home_team_id == my_id
    mine, theirs = (row.home_score, row.away_score) if home else (row.away_score, row.home_score)
    opp = await db.get(Team, row.away_team_id if home else row.home_team_id)

    entries = (
        await db.scalars(
            select(RosterEntry).where(RosterEntry.team_id == my_id, RosterEntry.week == last)
        )
    ).all()
    w = await load_week(db, league, last, {e.player_id for e in entries})
    lines = {e.player_id: player_line(w, e.player_id, e.slot) for e in entries}

    # The league's own points per player (the platform scored them), else our scoring.
    platform = (row.home_player_points if home else row.away_player_points) or {}

    def proj(ln: PlayerLine) -> float:
        return ln.projection.points if ln.projection else 0.0

    def actual(pid: int) -> float:
        if str(pid) in platform:
            return float(platform[str(pid)])
        return lines[pid].actual_points or 0.0

    starters = [
        StarterResult(e.player_id, e.slot, lines[e.player_id].position or "",
                      proj(lines[e.player_id]), actual(e.player_id))
        for e in entries if e.is_starter
    ]  # fmt: skip
    bench = [
        BenchedOption(e.player_id, lines[e.player_id].position or "", proj(lines[e.player_id]),
                      actual(e.player_id))
        for e in entries if e.slot == "BN"
    ]  # fmt: skip
    call = best_call(starters, bench)
    top = max(starters, key=lambda s: s.actual, default=None)
    return HomeRecap(
        week=last,
        my_score=mine,
        opponent_score=theirs,
        opponent_name=opp.name if opp else "Opponent",
        result="won" if mine > theirs else "lost" if mine < theirs else "tied",
        call_started=_ref(lines[call.started]) if call else None,
        call_over=_ref(lines[call.over]) if call else None,
        call_gain=call.gain if call else None,
        top_player=_ref(lines[top.player_id]) if top else None,
        top_points=top.actual if top else None,
    )
