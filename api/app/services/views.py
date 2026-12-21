"""Read-side assembly for the Matchup, Lineup, Player and Accuracy screens (API side).

Reads only PostgreSQL (ADR-016): rosters and scores from the last sync, projections from the
worker, final stats from nflverse. Never calls a platform or recomputes a projection.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    League,
    LeagueMembership,
    LiveGame,
    Matchup,
    Player,
    PlayerWeekStats,
    Projection,
    ProjectionGrade,
    RosterEntry,
    Team,
)
from app.errors import ApiError, NotFound
from app.model import metrics
from app.model.distribution import load_calibration
from app.model.lineup import LineupPlayer, QuestionablePlan, optimal_lineup
from app.model.projection import MODEL_VERSION
from app.model.scoring import check_rules, score, scoring_key
from app.model.value import starting_slots
from app.model.winprob import SimPlayer, simulate
from app.nfl_teams import espn_headshot_url, espn_logo_url
from app.schemas import (
    AccuracyOut,
    AccuracyWeek,
    Factor,
    LineupOut,
    MatchupOut,
    MoveOut,
    NewsOut,
    PlayerLine,
    PlayerProjectionOut,
    ProjectionOut,
    QuestionablePlanOut,
    ScoreboardGame,
    ScoreboardOut,
    ScoreboardTeam,
    SwapOut,
    TeamSide,
    WinOutlook,
)
from app.services.late_injuries import effective_status
from app.services.live import live_games_for_week
from app.services.news import PickedNote, last_practice, week_news
from app.services.player_sheet import season_view
from app.services.projections import GameInfo, has_kicked_off, week_games
from app.services.versions import CURRENT_VERSION, choose_projections, shown_version

ESTIMATED_GAME_LENGTH_S = 3 * 3600  # when the scoreboard is down: a game lasts about 3 hours


@dataclass
class WeekData:
    league: League
    week: int
    key: str
    players: dict[int, Player]
    projections: dict[int, Projection]
    games: dict[str, GameInfo]
    actuals: dict[int, float]  # player_id -> final points (games that are final)
    final_teams: set[str]
    now: datetime
    live: dict[str, LiveGame] = field(default_factory=dict)  # team -> ESPN game state
    live_points: dict[int, float] = field(default_factory=dict)  # platform points so far
    news: dict[int, PickedNote] = field(default_factory=dict)  # player_id -> note (ADR-083)
    practice: dict[int, str] = field(default_factory=dict)  # player_id -> last practice


def headshot(p: Player) -> str | None:
    if p.position == "DEF" and p.nfl_team:
        return espn_logo_url(p.nfl_team)
    return espn_headshot_url(p.espn_id) if p.espn_id else None


async def load_week(
    db: AsyncSession,
    league: League,
    week: int,
    player_ids: set[int],
    *,
    preview: bool = False,
    notes: bool = True,
) -> WeekData:
    """`preview`: the owner viewing the unshipped model (ADR-081); its rows replace 1.0.0's.
    `notes=False` skips news and practice (Rankings loads every player and shows neither)."""
    key = league.scoring_key or scoring_key(league.scoring_rules)
    players = {p.id: p for p in await db.scalars(select(Player).where(Player.id.in_(player_ids)))}
    projections = choose_projections(  # frozen rows keep their version (backlog M-01)
        await db.scalars(
            select(Projection).where(
                Projection.player_id.in_(player_ids),
                Projection.season == league.season,
                Projection.week == week,
                Projection.scoring_key == key,
            )
        ),
        CURRENT_VERSION,
        preview=preview,
    )
    games = await week_games(db, league.season, week)
    final_teams = await _final_teams(db, league.season, week)

    gsis = {p.gsis_id: p.id for p in players.values() if p.gsis_id}
    rows = (
        await db.scalars(
            select(PlayerWeekStats).where(
                PlayerWeekStats.season == league.season,
                PlayerWeekStats.week == week,
                PlayerWeekStats.gsis_id.in_(list(gsis)),
            )
        )
    ).all()
    actuals: dict[int, float] = {}
    if rows:
        frame = pd.DataFrame([{**r.stats, "position": r.position} for r in rows])
        for r, pts in zip(rows, score(frame, league.scoring_rules), strict=True):
            actuals[gsis[r.gsis_id]] = float(pts)
    for pid, p in players.items():  # final game, no stat row: scored 0
        if p.nfl_team in final_teams and pid not in actuals:
            actuals[pid] = 0.0
    live = await live_games_for_week(db, league.season, week)
    news: dict[int, PickedNote] = {}
    practice: dict[int, str] = {}
    if notes:
        statuses = {pid: effective_status(p, league.season, week) for pid, p in players.items()}
        news = await week_news(db, list(players.values()), league.season, week, statuses)
        practice = await last_practice(db, list(players.values()), league.season, week)
    return WeekData(league, week, key, players, projections, games, actuals, final_teams,
                    datetime.now(UTC), live, news=news, practice=practice)  # fmt: skip


async def _final_teams(db: AsyncSession, season: int, week: int) -> set[str]:
    from app.db.models import NflGame

    games = await db.scalars(
        select(NflGame).where(
            NflGame.season == season, NflGame.week == week, NflGame.home_score.is_not(None)
        )
    )
    return {t for g in games for t in (g.home, g.away)}


def player_line(w: WeekData, player_id: int, slot: str) -> PlayerLine:
    p = w.players[player_id]
    team = p.nfl_team or ""
    game = w.games.get(team)
    live = w.live.get(team)
    if game is None:
        status, opp = "bye", None
    elif p.nfl_team in w.final_teams or (live is not None and live.state == "final"):
        status, opp = "final", None
    elif (live is not None and live.state in ("in_progress", "halftime")) or (
        live is None and has_kicked_off(game, w.now)
    ):
        status, opp = "in_progress", None
    else:
        status, opp = "upcoming", None
    if game is not None:
        opp = ("vs " if game.home else "@") + game.opponent
    proj = w.projections.get(player_id)
    live_pts = w.live_points.get(player_id)
    actual = w.actuals.get(player_id) if status == "final" else None
    if status == "final" and actual is None:
        actual = live_pts  # nflverse publishes the next day; the platform's number until then
    remaining: float | None = None
    if status == "in_progress":
        if live is not None:
            remaining = live.remaining_fraction
        elif game is not None and game.kickoff_at is not None:
            elapsed = (w.now - game.kickoff_at).total_seconds()
            remaining = max(0.0, 1.0 - elapsed / ESTIMATED_GAME_LENGTH_S)
    return PlayerLine(
        player_id=p.id,
        name=p.name,
        position=p.position,
        nfl_team=p.nfl_team,
        headshot_url=headshot(p),
        slot=slot,
        injury_status=effective_status(p, w.league.season, w.week),
        opponent=opp,
        kickoff_at=game.kickoff_at if game else None,
        game_status=status,
        projection=ProjectionOut.model_validate(proj) if proj else None,
        actual_points=actual,
        live_points=live_pts if status in ("in_progress", "final") else None,
        game_detail=live.detail if live is not None and status != "upcoming" else None,
        has_ball=bool(live and status == "in_progress" and live.possession == p.nfl_team),
        remaining_fraction=remaining,
        news=news_out(w.news.get(p.id)),
        practice=w.practice.get(p.id),
    )


def news_out(picked: PickedNote | None) -> NewsOut | None:
    if picked is None:
        return None
    n = picked.note
    return NewsOut(headline=n.headline, story=n.story, published=n.published,
                   this_week=picked.this_week)  # fmt: skip


def sim_player(line: PlayerLine, floor: float) -> SimPlayer:
    if line.actual_points is not None:
        a = line.actual_points
        return SimPlayer(a, a, a, a)
    so_far = line.live_points or 0.0
    if line.projection is None:
        return SimPlayer(so_far, so_far, so_far, so_far)
    pr = line.projection
    r = 1.0 if line.remaining_fraction is None else line.remaining_fraction
    # Before kickoff he may not play (ADR-068); once his game starts, live points tell.
    plays = pr.p_play if line.game_status == "upcoming" and pr.p_play is not None else 1.0
    # Live: what he has, plus his projected range scaled by the share of the game left.
    return SimPlayer(so_far + pr.p10 * r, so_far + pr.p50 * r, so_far + pr.p90 * r,
                     so_far + min(floor, pr.p10) * r, p_play=plays)  # fmt: skip


def _floors() -> dict[str, float]:
    return {pos: fit.floor for pos, fit in load_calibration(MODEL_VERSION).positions.items()}


def projected_points(ln: PlayerLine) -> float:
    """Final points if the game is over; else points so far + projection for what's left."""
    if ln.actual_points is not None:
        return ln.actual_points
    proj = ln.projection.points if ln.projection else 0.0
    if (
        ln.projection is not None
        and ln.projection.expected is not None
        and ln.game_status == "upcoming"
    ):
        proj = ln.projection.expected  # team totals count the chance he plays (ADR-068)
    r = 1.0 if ln.remaining_fraction is None else ln.remaining_fraction
    return (ln.live_points or 0.0) + proj * r


def projected_total(lines: list[PlayerLine]) -> float:
    return round(sum(projected_points(ln) for ln in lines), 2)


async def _roster(db: AsyncSession, team_id: int, week: int) -> list[RosterEntry]:
    return list(
        await db.scalars(
            select(RosterEntry).where(RosterEntry.team_id == team_id, RosterEntry.week == week)
        )
    )


# Where each slot sits on Lineup and Matchup (owner, ADR-154); every kind of flex sits at _FLEX.
_SHOWN_ORDER = {"QB": 0, "RB": 1, "WR": 2, "TE": 3, "DEF": 5, "K": 6}
_FLEX = 4


def shown_slots(roster_slots: Sequence[str]) -> list[str]:
    """The league's own starting slots, however many of each, in the order the screens list
    them: QB, RB, WR, TE, the flexes (in the platform's order), defense, kicker."""
    return sorted(starting_slots(roster_slots), key=lambda s: _SHOWN_ORDER.get(s, _FLEX))


def _slot_order(league: League, entries: list[RosterEntry]) -> list[RosterEntry]:
    order = {
        s: i
        for i, s in enumerate(dict.fromkeys(shown_slots(league.roster_slots) + league.roster_slots))
    }
    return sorted(entries, key=lambda e: (order.get(e.slot, 99), e.id))


def _resolve_week(league: League, week: int | None) -> int:
    week = week or league.current_week
    if week is None:
        raise ApiError(409, "not_synced", "This league hasn't finished its first sync yet")
    if not 1 <= week <= 18:
        raise ApiError(422, "invalid", "week must be between 1 and 18")
    return week


def _my_team_id(m: LeagueMembership) -> int:
    if m.my_team_id is None:
        raise ApiError(409, "team_not_chosen", "Choose your team in this league first")
    return m.my_team_id


async def _side(
    db: AsyncSession, w: WeekData, team: Team, entries: list[RosterEntry], score: float | None
) -> TeamSide:
    starters = [player_line(w, e.player_id, e.slot) for e in entries if e.is_starter]
    return TeamSide(
        team_id=team.id,
        name=team.name,
        owner_name=team.owner_name,
        avatar_url=team.avatar_url,
        record=_record(team),
        score=score,
        projected_total=projected_total(starters),
        starters=starters,
        bench=[player_line(w, e.player_id, e.slot) for e in entries if not e.is_starter],
    )


def _record(team: Team) -> str:
    return f"{team.wins}-{team.losses}" + (f"-{team.ties}" if team.ties else "")


def _row_points(row: Matchup) -> dict[int, float]:
    """The platform's points so far for every player in one matchup row."""
    out: dict[int, float] = {}
    for pts in (row.home_player_points or {}, row.away_player_points or {}):
        out.update({int(pid): float(v) for pid, v in pts.items()})
    return out


def outlook(mine: list[PlayerLine], theirs: list[PlayerLine]) -> WinOutlook:
    floors = _floors()
    r = simulate(
        [sim_player(ln, floors.get(ln.position or "", 0.0)) for ln in mine],
        [sim_player(ln, floors.get(ln.position or "", 0.0)) for ln in theirs],
    )
    return WinOutlook(
        win_probability=r.win_prob,
        my_median=r.my_median,
        opponent_median=r.opp_median,
        my_range=(r.my_p10, r.my_p90),
        opponent_range=(r.opp_p10, r.opp_p90),
    )


def _live_flags(w: WeekData, starters: list[PlayerLine], row: Matchup | None) -> dict[str, Any]:
    live = any(ln.game_status == "in_progress" for ln in starters)
    teams = {ln.nfl_team for ln in starters if ln.game_status == "in_progress"}
    source = None
    if live:
        source = "scoreboard" if all(t in w.live for t in teams) else "kickoff_estimate"
    return {
        "live": live,
        "clock_source": source,
        "scores_updated_at": row.updated_at if row is not None else None,
    }


# --------------------------------------------------------------------------- screens
async def matchup_view(
    db: AsyncSession,
    league: League,
    m: LeagueMembership,
    week: int | None,
    *,
    preview: bool = False,
    team_id: int | None = None,
) -> MatchupOut:
    """The user's matchup, or with `team_id` any pair in the league seen from that team
    (Around the league, ADR-132)."""
    week = _resolve_week(league, week)
    user_team = _my_team_id(m)
    my_id = user_team if team_id is None else team_id
    if team_id is not None:
        team = await db.get(Team, team_id)
        if team is None or team.league_id != league.id:
            raise NotFound("Team not found")
    row = await db.scalar(
        select(Matchup).where(
            Matchup.league_id == league.id,
            Matchup.week == week,
            (Matchup.home_team_id == my_id) | (Matchup.away_team_id == my_id),
        )
    )
    opp_id = None
    my_score = opp_score = None
    live_points: dict[int, float] = {}
    if row is not None:
        mine_home = row.home_team_id == my_id
        opp_id = row.away_team_id if mine_home else row.home_team_id
        my_score = row.home_score if mine_home else row.away_score
        opp_score = row.away_score if mine_home else row.home_score
        live_points = _row_points(row)

    my_entries = await _roster(db, my_id, week)
    opp_entries = await _roster(db, opp_id, week) if opp_id else []
    ids = {e.player_id for e in my_entries + opp_entries}
    w = await load_week(db, league, week, ids, preview=preview)
    w.live_points = live_points

    my_team = await db.get(Team, my_id)
    assert my_team is not None
    me = await _side(db, w, my_team, _slot_order(league, my_entries), my_score)
    opponent = None
    if opp_id:
        opp_team = await db.get(Team, opp_id)
        assert opp_team is not None
        opponent = await _side(db, w, opp_team, _slot_order(league, opp_entries), opp_score)
    return MatchupOut(
        league_id=league.id,
        week=week,
        as_of=league.last_synced_at,
        model_version=shown_version(w.projections.values(), CURRENT_VERSION),
        slots=shown_slots(league.roster_slots),
        me=me,
        opponent=opponent,
        mine=user_team in (my_id, opp_id),
        outlook=outlook(me.starters, opponent.starters) if opponent else None,
        unsupported_rules=sorted(check_rules(league.scoring_rules).unsupported),
        **_live_flags(w, me.starters + (opponent.starters if opponent else []), row),
    )


async def scoreboard_view(
    db: AsyncSession,
    league: League,
    m: LeagueMembership,
    week: int | None,
    *,
    preview: bool = False,
) -> ScoreboardOut:
    """Every matchup of the week with scores, projected totals and the home team's chance
    (Around the league, ADR-132). One week load for the whole league."""
    week = _resolve_week(league, week)
    rows = [
        r
        for r in await db.scalars(
            select(Matchup)
            .where(Matchup.league_id == league.id, Matchup.week == week)
            .order_by(Matchup.id)
        )
        if r.away_team_id is not None
    ]
    team_ids = {t for r in rows for t in (r.home_team_id, r.away_team_id) if t is not None}
    teams = {t.id: t for t in await db.scalars(select(Team).where(Team.id.in_(team_ids)))}
    by_team: dict[int, list[RosterEntry]] = {t: [] for t in team_ids}
    for e in await db.scalars(
        select(RosterEntry).where(RosterEntry.team_id.in_(team_ids), RosterEntry.week == week)
    ):
        by_team[e.team_id].append(e)
    entries = {t: _slot_order(league, es) for t, es in by_team.items()}
    w = await load_week(
        db, league, week, {e.player_id for es in entries.values() for e in es}, preview=preview
    )
    for r in rows:
        w.live_points.update(_row_points(r))

    def starters(team_id: int) -> list[PlayerLine]:
        return [player_line(w, e.player_id, e.slot) for e in entries[team_id] if e.is_starter]

    def side(team_id: int, score: float | None, lines: list[PlayerLine]) -> ScoreboardTeam:
        t = teams[team_id]
        return ScoreboardTeam(team_id=t.id, name=t.name, avatar_url=t.avatar_url,
                              record=_record(t), score=score,
                              projected_total=projected_total(lines))  # fmt: skip

    games = []
    for r in rows:
        assert r.away_team_id is not None
        home, away = starters(r.home_team_id), starters(r.away_team_id)
        everyone = [ln for ln in home + away if ln.game_status != "bye"]
        state = (
            "live" if any(ln.game_status == "in_progress" for ln in everyone)
            else "final" if everyone and all(ln.game_status == "final" for ln in everyone)
            else "upcoming"
        )  # fmt: skip
        games.append(
            ScoreboardGame(
                home=side(r.home_team_id, r.home_score, home),
                away=side(r.away_team_id, r.away_score, away),
                win_probability=outlook(home, away).win_probability,
                state=state,
                mine=m.my_team_id in (r.home_team_id, r.away_team_id),
            )
        )
    games.sort(key=lambda g: not g.mine)
    return ScoreboardOut(league_id=league.id, week=week, games=games)


async def lineup_view(
    db: AsyncSession,
    league: League,
    m: LeagueMembership,
    week: int | None,
    *,
    preview: bool = False,
    with_outlook: bool = True,
) -> LineupOut:
    """`with_outlook=False` skips the opponent's week and the win chances (Home doesn't show
    them)."""
    week = _resolve_week(league, week)
    my_id = _my_team_id(m)
    entries = _slot_order(league, await _roster(db, my_id, week))
    # The matchup row carries the platform's points so far for both sides: without them a live
    # game reads 0 here while Matchup shows the real score.
    row = await db.scalar(
        select(Matchup).where(
            Matchup.league_id == league.id,
            Matchup.week == week,
            (Matchup.home_team_id == my_id) | (Matchup.away_team_id == my_id),
        )
    )
    live_points = _row_points(row) if row is not None else {}
    w = await load_week(db, league, week, {e.player_id for e in entries}, preview=preview)
    w.live_points = live_points
    lines = {e.player_id: player_line(w, e.player_id, e.slot) for e in entries}

    def pts(ln: PlayerLine) -> float:
        if ln.actual_points is not None:
            return ln.actual_points
        return ln.projection.points if ln.projection else 0.0

    def chance(ln: PlayerLine) -> tuple[float, float | None, datetime | None]:
        """(p_play, expected, kickoff) while his game is upcoming (model 2.0.0 rows only)."""
        pr = ln.projection
        if ln.game_status != "upcoming" or pr is None or pr.p_play is None:
            return 1.0, None, ln.kickoff_at if ln.game_status == "upcoming" else None
        return pr.p_play, pr.expected, ln.kickoff_at

    roster = [
        LineupPlayer(
            player_id=e.player_id,
            position=w.players[e.player_id].position or "",
            points=pts(lines[e.player_id]),
            current_slot=e.slot,
            locked=lines[e.player_id].game_status in ("in_progress", "final"),
            p_play=chance(lines[e.player_id])[0],
            expected=chance(lines[e.player_id])[1],
            kickoff_at=chance(lines[e.player_id])[2],
        )
        for e in entries
    ]
    result = optimal_lineup(league.roster_slots, roster)

    # Win chance now vs with the optimal lineup, against this week's opponent.
    opp_lines: list[PlayerLine] = []
    if with_outlook and row is not None:
        opp_id = row.away_team_id if row.home_team_id == my_id else row.home_team_id
        if opp_id:
            # In Matchup's order, so the seeded simulation gives the same chance on both screens.
            opp_entries = [
                e for e in _slot_order(league, await _roster(db, opp_id, week)) if e.is_starter
            ]
            ow = await load_week(
                db, league, week, {e.player_id for e in opp_entries}, preview=preview
            )
            ow.live_points = live_points
            opp_lines = [player_line(ow, e.player_id, e.slot) for e in opp_entries]

    starters = [lines[e.player_id] for e in entries if e.is_starter]
    optimal_lines = [lines[pid] for _, pid in result.slots if pid is not None]
    win_now = win_best = None
    if opp_lines:
        win_now = outlook(starters, opp_lines).win_probability
        win_best = outlook(optimal_lines, opp_lines).win_probability

    return LineupOut(
        league_id=league.id,
        week=week,
        as_of=league.last_synced_at,
        model_version=shown_version(w.projections.values(), CURRENT_VERSION),
        slots=shown_slots(league.roster_slots),
        starters=starters,
        bench=[lines[e.player_id] for e in entries if not e.is_starter],
        optimal=result.slots,
        swaps=[
            SwapOut(
                slot=s.slot,
                player_in=lines[s.player_in],
                player_out=lines[s.player_out] if s.player_out is not None else None,
                gain=s.gain,
            )
            for s in result.swaps
        ],
        moves=[
            MoveOut(player=lines[m.player_id], from_slot=m.from_slot, to_slot=m.to_slot)
            for m in result.moves
        ],
        questionable=[questionable_out(p, lines) for p in result.plans],
        current_points=result.current_points,
        optimal_points=result.optimal_points,
        win_probability_current=win_now,
        win_probability_optimal=win_best,
    )


EASTERN = ZoneInfo("America/New_York")  # advice reads in NFL time


def _when(t: datetime | None) -> str:
    """'7:00 PM ET Sun' for advice text."""
    if t is None:
        return "his status time"
    return t.astimezone(EASTERN).strftime("%-I:%M %p ET %a")


def questionable_out(plan: QuestionablePlan, lines: dict[int, PlayerLine]) -> QuestionablePlanOut:
    """A plan in words (ADR-082)."""
    me = lines[plan.player_id]
    fb = lines[plan.fallback] if plan.fallback is not None else None
    chance = f"{plan.p_play:.0%} to play"
    if plan.kind == "start_if_active":
        advice = (f"Start {me.name} if he is active ({chance}); if he is out, swap in {fb.name} "
                  f"before {_when(plan.status_due)}." if fb else
                  f"Start {me.name} if he is active ({chance}); no bench player can replace "
                  "him in time.")  # fmt: skip
    elif plan.kind == "decided_start":
        advice = (f"Starting {me.name} ({chance}): his status comes too late to swap anyone in, "
                  "and he is still the better bet.")  # fmt: skip
    elif plan.kind == "decided_bench":
        taker = fb.name if fb else "the healthy option"
        advice = (f"Benching {me.name} ({chance}): his status comes after every eligible bench "
                  f"player has locked, so {taker} starts now.")  # fmt: skip
    else:  # benched_low_chance
        advice = (f"{me.name} is unlikely to play ({chance}); "
                  f"{fb.name if fb else 'a healthy player'} starts. If he is active, consider "
                  "swapping him in.")  # fmt: skip
    return QuestionablePlanOut(player=me, kind=plan.kind, slot=plan.slot, p_play=plan.p_play,
                               status_due=plan.status_due, fallback=fb, advice=advice)  # fmt: skip


async def player_projection_view(
    db: AsyncSession,
    league: League,
    player_id: int,
    week: int | None,
    *,
    preview: bool = False,
) -> PlayerProjectionOut:
    week = _resolve_week(league, week)
    player = await db.get(Player, player_id)
    if player is None:
        raise NotFound("Player not found", code="player_not_found")
    w = await load_week(db, league, week, {player_id}, preview=preview)
    entry = await db.scalar(
        select(RosterEntry.slot)
        .join(Team, Team.id == RosterEntry.team_id)
        .where(Team.league_id == league.id, RosterEntry.week == week,
               RosterEntry.player_id == player_id)
    )  # fmt: skip
    if entry is not None:
        # The platform's points so far, from his team's matchup row: the sheet leads with them
        # mid-game (owner, 2026-12-20). A free agent has no live source.
        for row in await db.scalars(
            select(Matchup).where(Matchup.league_id == league.id, Matchup.week == week)
        ):
            w.live_points.update(_row_points(row))
    line = player_line(w, player_id, entry or "FA")
    proj = w.projections.get(player_id)

    this_week = line.projection.points if line.projection else None
    return PlayerProjectionOut(
        player=line,
        factors=[Factor(**f) for f in (proj.factors if proj else [])],
        season=await season_view(db, league, player, week, this_week),
        unsupported_rules=sorted(check_rules(league.scoring_rules).unsupported),
    )


def _version_order(version: str) -> tuple[int, ...]:
    return tuple(int(x) if x.isdigit() else -1 for x in version.split("."))


async def accuracy_view(
    db: AsyncSession, league: League, model_version: str | None = None
) -> AccuracyOut:
    """Genuine (pre-kickoff), graded projections for players rostered in this league, plus
    backtest rows for weeks the app missed (ADR-087), each such week labelled `backtest`.

    One model version at a time (default: the current one, or when it has nothing graded yet, the
    newest version that has): projections from different versions are never averaged together.
    `available_versions` lists every version with graded rows, so
    the history before a version bump stays reachable (backlog M-01).
    """
    key = league.scoring_key or scoring_key(league.scoring_rules)
    rostered = (
        select(RosterEntry.player_id)
        .join(Team, Team.id == RosterEntry.team_id)
        .where(Team.league_id == league.id)
    )
    available = sorted(
        await db.scalars(
            select(Projection.model_version)
            .join(ProjectionGrade, ProjectionGrade.projection_id == Projection.id)
            .where(
                Projection.scoring_key == key,
                Projection.season == league.season,
                Projection.player_id.in_(rostered),
                or_(ProjectionGrade.genuine.is_(True), Projection.source == "backtest"),
            )
            .distinct()
        )
    )
    version = model_version or CURRENT_VERSION
    if model_version is None and version not in available and available:
        version = max(available, key=_version_order)
    rows = (
        await db.execute(
            select(Projection, ProjectionGrade, Player.position)
            .join(ProjectionGrade, ProjectionGrade.projection_id == Projection.id)
            .join(Player, Player.id == Projection.player_id)
            .where(
                Projection.scoring_key == key,
                Projection.season == league.season,
                Projection.model_version == version,
                Projection.player_id.in_(rostered),
                or_(ProjectionGrade.genuine.is_(True), Projection.source == "backtest"),
            )
        )
    ).all()
    if not rows:
        return AccuracyOut(league_id=league.id, model_version=version, n=0, mae=None,
                           bias=None, coverage_80=None, by_position={}, weeks=[],
                           available_versions=available)  # fmt: skip
    df = pd.DataFrame(
        [
            {"position": pos, "season": pr.season, "week": pr.week, "proj": pr.points,
             "actual": g.actual_points, "p10": pr.p10, "p90": pr.p90, "source": pr.source}
            for pr, g, pos in rows
        ]
    )  # fmt: skip
    overall = metrics.grade(df)
    by_pos: dict[str, dict[str, Any]] = metrics.grade_by_position(df)
    weeks = []
    for wk, g in df.groupby("week"):
        graded = metrics.grade(g)
        weeks.append(
            AccuracyWeek(
                week=int(str(wk)),
                n=len(g),
                mae=round(graded["mae"], 2),
                coverage_80=round(graded["coverage_80"], 3),
                source="backtest" if (g["source"] == "backtest").all() else "live",
            )
        )
    return AccuracyOut(
        league_id=league.id,
        model_version=version,
        n=overall["n"],
        mae=round(overall["mae"], 2),
        bias=round(overall["bias"], 2),
        coverage_80=round(overall["coverage_80"], 3),
        by_position={
            pos: {
                "n": float(v["n"]),
                "mae": round(v["mae"], 2),
                "coverage_80": round(v["coverage_80"], 3),
            }
            for pos, v in by_pos.items()
        },
        weeks=weeks,
        available_versions=available,
    )
