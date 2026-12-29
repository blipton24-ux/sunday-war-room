"""Playoff and title odds for a league: gather, simulate, save, read (P5).

The sync job works them out; screens only read what is saved. The simulation itself is
`app/model/season_sim.py`.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, fields
from datetime import datetime
from functools import partial

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import Bracket, SeasonRules
from app.db.models import (
    League,
    LeagueSchedule,
    Matchup,
    Player,
    Projection,
    SeasonOdds,
    SyncRun,
    Team,
)
from app.logging import get_logger
from app.model.distribution import load_ranges
from app.model.injury_rates import load_injury_rates
from app.model.ml.train import METHOD_VERSION
from app.model.rest_of_season import LAST_NFL_WEEK, last_fantasy_week
from app.model.scoring import scoring_key
from app.model.season_sim import (
    STRENGTH_SD,
    PlayoffGame,
    Playoffs,
    Result,
    SimPlayer,
    SimTeam,
    SimulationRefused,
    TeamOdds,
    real_results,
    simulate_season,
)
from app.services.projections import league_horizon
from app.services.versions import CURRENT_VERSION
from app.services.waivers import league_rosters, weekly_points

log = get_logger("season_odds")

# Ten leagues can sync at once and a simulation holds hundreds of MB: take them a few at a time.
SIMULATIONS_AT_ONCE = 2
_SIMULATORS = ThreadPoolExecutor(max_workers=SIMULATIONS_AT_ONCE, thread_name_prefix="odds")


def league_rules(league: League) -> SeasonRules:
    saved = league.season_rules or {}
    return SeasonRules(**{f.name: saved[f.name] for f in fields(SeasonRules) if f.name in saved})


def first_unplayed_week(rules: SeasonRules, teams: list[Team], week: int) -> int:
    """The week the records don't count yet. A week that has just ended can still be "current"
    while the records already include it."""
    start = rules.playoff_week_start
    if start is None or week >= start:
        return week
    per_week = 2 if rules.median_game else 1
    counted = max((t.wins + t.losses + t.ties for t in teams), default=0) // per_week
    return min(max(week, rules.start_week + counted), start)


async def _sim_teams(
    db: AsyncSession, league: League, teams: list[Team], week: int
) -> list[SimTeam]:
    """Each team's players who may start, with their points for the rest of the season."""
    points = await weekly_points(db, league, week, league_horizon(league, week), "ros")
    entries = await league_rosters(db, league.id, week)
    ids = {e.player_id for e in entries}
    named = await db.execute(select(Player.id, Player.position).where(Player.id.in_(ids)))
    positions = {pid: position for pid, position in named}
    chances = await db.execute(
        select(Projection.player_id, Projection.p_play).where(
            Projection.player_id.in_(ids),
            Projection.season == league.season,
            Projection.week == week,
            Projection.scoring_key == (league.scoring_key or scoring_key(league.scoring_rules)),
            Projection.model_version == CURRENT_VERSION,
            Projection.p_play.is_not(None),
        )
    )
    p_play = {pid: {week: float(p)} for pid, p in chances if p is not None}
    rosters: dict[int, list[SimPlayer]] = {t.id: [] for t in teams}
    for e in entries:
        position = positions.get(e.player_id)
        if e.slot != "TAXI" and position and e.player_id in points and e.team_id in rosters:
            rosters[e.team_id].append(
                SimPlayer(e.player_id, position, points[e.player_id], p_play.get(e.player_id, {}))
            )
    return [
        SimTeam(t.id, rosters[t.id], t.wins, t.losses, t.ties, t.points_for, t.division)
        for t in teams
    ]


async def _played(db: AsyncSession, league: League, before: int, start: int) -> list[Result]:
    """Regular-season meetings already decided, for a head-to-head tiebreaker."""
    rows = await db.scalars(
        select(Matchup).where(
            Matchup.league_id == league.id, Matchup.week >= start, Matchup.week < before
        )
    )
    out: list[Result] = []
    for m in rows:
        if m.away_team_id is None or m.home_score is None or m.away_score is None:
            continue
        won = 1.0 if m.home_score > m.away_score else 0.0 if m.home_score < m.away_score else 0.5
        out.append((m.home_team_id, m.away_team_id, won))
    return out


async def _banked(
    db: AsyncSession, league: League, start: int, before: int
) -> dict[int, dict[int, float]]:
    """team -> week -> points scored in the playoff weeks already over."""
    rows = await db.scalars(
        select(Matchup).where(
            Matchup.league_id == league.id, Matchup.week >= start, Matchup.week < before
        )
    )
    out: dict[int, dict[int, float]] = {}
    for m in rows:
        sides = ((m.home_team_id, m.home_score), (m.away_team_id, m.away_score))
        for team_id, score in sides:
            if team_id is not None and score is not None:
                out.setdefault(team_id, {})[m.week] = score
    return out


def _playoffs(bracket: Bracket, teams: list[Team]) -> Playoffs:
    """The platform's bracket with our team ids; a game naming a team we lack is refused."""
    ids = {t.external_id: t.id for t in teams}
    try:
        games = [
            PlayoffGame(
                g.round,
                ids[g.team_external_id],
                ids[g.opponent_external_id] if g.opponent_external_id else None,
                ids[g.winner_external_id] if g.winner_external_id else None,
            )
            for g in bracket.games
        ]
        seeds = {ids[external]: seed for external, seed in bracket.seeds.items()}
    except KeyError as exc:
        raise SimulationRefused(
            "this league's playoff bracket isn't one we can follow yet"
        ) from exc
    return Playoffs(games, seeds)


def _settled(
    bracket: Bracket | None,
    teams: list[Team],
    rules: SeasonRules,
    week: int,
    banked: dict[int, dict[int, float]],
) -> dict[int, tuple[str, int | None]] | None:
    """The real results; None when there is a bracket we can't read."""
    if bracket is None:
        return {}
    if not bracket.games:
        return None
    try:
        return real_results(_playoffs(bracket, teams), rules, [t.id for t in teams], week, banked)
    except SimulationRefused:
        return None


async def _latest_results(db: AsyncSession, league: League) -> dict[int, tuple[str, int | None]]:
    """What the latest saved week had settled, team by team."""
    rows = await db.scalars(
        select(SeasonOdds).where(SeasonOdds.league_id == league.id).order_by(SeasonOdds.week)
    )
    latest = {r.team_id: (r.result, r.out_round) for r in rows}
    return {team_id: (result, lost) for team_id, (result, lost) in latest.items() if result}


async def champion_known(db: AsyncSession, league_id: int) -> bool:
    won = select(SeasonOdds.id).where(
        SeasonOdds.league_id == league_id, SeasonOdds.result == "champion"
    )
    return await db.scalar(won.limit(1)) is not None


async def record_results(
    db: AsyncSession, league: League, bracket: Bracket, scores: Mapping[str, Mapping[int, float]]
) -> int:
    """Save how the season ended, with no odds, once the NFL weeks are all over. `scores`:
    platform team -> week -> points. Returns the teams saved."""
    teams = list(await db.scalars(select(Team).where(Team.league_id == league.id)))
    rules = league_rules(league)
    banked = {t.id: dict(scores.get(t.external_id, {})) for t in teams}
    settled = _settled(bracket, teams, rules, LAST_NFL_WEEK + 1, banked)
    if not settled:
        return 0
    latest = await db.scalar(
        select(func.max(SeasonOdds.week)).where(SeasonOdds.league_id == league.id)
    )
    final = last_fantasy_week(rules.playoff_week_start, rules.playoff_teams, rules.playoff_round)
    week = max(latest or 0, final)
    stmt = insert(SeasonOdds).values(
        [
            {
                "league_id": league.id,
                "team_id": t.id,
                "week": week,
                "result": settled.get(t.id, (None, None))[0],
                "out_round": settled.get(t.id, (None, None))[1],
            }
            for t in teams
        ]
    )
    columns = ("result", "out_round", "computed_at")
    await db.execute(
        stmt.on_conflict_do_update(
            index_elements=[SeasonOdds.team_id, SeasonOdds.week],
            set_={name: getattr(stmt.excluded, name) for name in columns},
        )
    )
    await db.commit()
    return len(teams)


def _row(odds: TeamOdds) -> dict[str, object]:
    return {
        "playoffs": odds.playoffs,
        "title": odds.title,
        "bye": odds.bye,
        "expected_wins": odds.expected_wins,
        "seeds": list(odds.seeds),
        "games": [asdict(g) for g in odds.games],
        "result": odds.result,
        "out_round": odds.out_round,
        "reason": None,
    }


async def compute_season_odds(
    db: AsyncSession, league: League, week: int, bracket: Bracket | None = None
) -> int:
    """Work out and save this week's odds for every team. Returns the teams saved; 0 while
    there is nothing to work them out from, or for a week older than one already saved."""
    latest = await db.scalar(
        select(func.max(SeasonOdds.week)).where(SeasonOdds.league_id == league.id)
    )
    if latest is not None and latest > week:
        return 0
    teams = list(await db.scalars(select(Team).where(Team.league_id == league.id)))
    rules = league_rules(league)
    current = first_unplayed_week(rules, teams, week)
    sim_teams = await _sim_teams(db, league, teams, week)
    last = last_fantasy_week(rules.playoff_week_start, rules.playoff_teams, rules.playoff_round)
    if current <= last and not any(t.players for t in sim_teams):
        return 0
    schedule = [
        (s.week, s.home_team_id, s.away_team_id)
        for s in await db.scalars(
            select(LeagueSchedule).where(LeagueSchedule.league_id == league.id)
        )
    ]
    start = rules.playoff_week_start
    paired = {week for week, _, _ in schedule}
    to_play = range(max(current, rules.start_week), start or 0)
    if not rules.unsupported and any(w not in paired for w in to_play):
        return 0  # the schedule isn't saved (yet): not ready, rather than a mismatch
    played = await _played(db, league, min(current, start or current), rules.start_week)
    banked = await _banked(db, league, start, current) if start else {}

    empty = dict.fromkeys(
        ("playoffs", "title", "bye", "expected_wins", "seeds", "games", "result", "out_round")
    )
    rows: dict[int, dict[str, object]]
    try:
        simulate = partial(
            simulate_season,
            sim_teams,
            schedule,
            league.roster_slots,
            rules,
            current,
            load_ranges(METHOD_VERSION).for_rules(league.scoring_rules),
            injuries=load_injury_rates(),
            played=played,
            seed=league.id,  # the same all season, so odds don't flicker
            strength_sd=STRENGTH_SD,
            playoffs=None if bracket is None else _playoffs(bracket, teams),
            banked=banked,
        )
        result = await asyncio.get_running_loop().run_in_executor(_SIMULATORS, simulate)
        rows = {team_id: _row(odds) for team_id, odds in result.items()}
    except SimulationRefused as exc:
        # no odds, but what the real bracket has settled is still true
        settled = _settled(bracket, teams, rules, current, banked)
        if settled is None:  # a bracket we can't read unsettles nothing
            settled = await _latest_results(db, league)
        rows = {}
        for t in teams:
            result_of, lost_in = settled.get(t.id, (None, None))
            refused = {"reason": str(exc)[:200], "result": result_of, "out_round": lost_in}
            rows[t.id] = {**empty, **refused}

    stmt = insert(SeasonOdds).values(
        [
            {"league_id": league.id, "team_id": team_id, "week": week, **row}
            for team_id, row in rows.items()
        ]
    )
    columns = [*empty, "reason", "computed_at"]
    await db.execute(
        stmt.on_conflict_do_update(
            index_elements=[SeasonOdds.team_id, SeasonOdds.week],
            set_={name: getattr(stmt.excluded, name) for name in columns},
        )
    )
    await db.commit()
    return len(rows)


async def recover(db: AsyncSession, league: League) -> None:
    """Clear a failed odds step off the session. A database too broken for that is logged: the
    sync it follows has already been saved."""
    try:
        await db.rollback()
        await db.refresh(league)
    except Exception as exc:
        log.warning("odds_recovery_failed", error=str(exc))


async def season_odds_safely(
    db: AsyncSession, league: League, week: int, bracket: Bracket | None = None
) -> None:
    """`compute_season_odds` for the sync: a failure is logged, never passed on."""
    league_id = league.id  # read now: a rollback expires the object
    try:
        saved = await compute_season_odds(db, league, week, bracket)
    except Exception as exc:
        log.warning("season_odds_failed", league_id=league_id, week=week, error=str(exc))
        await recover(db, league)
    else:
        log.info("season_odds_computed", league_id=league_id, week=week, teams=saved)


async def saved_odds(db: AsyncSession, team_id: int, week: int) -> SeasonOdds | None:
    return await db.scalar(
        select(SeasonOdds).where(SeasonOdds.team_id == team_id, SeasonOdds.week == week)
    )


async def latest_odds(db: AsyncSession, team_id: int) -> SeasonOdds | None:
    """The team's latest saved week: how its season stands until a newer read says otherwise."""
    return await db.scalar(
        select(SeasonOdds)
        .where(SeasonOdds.team_id == team_id)
        .order_by(SeasonOdds.week.desc())
        .limit(1)
    )


async def synced_since(db: AsyncSession, league_id: int, moment: datetime) -> bool:
    """Whether a sync that began after `moment` has finished. Its odds step is its last work, so
    odds from before it are ones it failed to replace."""
    newer = select(SyncRun.id).where(
        SyncRun.kind == "sync_league",
        SyncRun.league_id == league_id,
        SyncRun.status == "done",
        SyncRun.started_at > moment,
    )
    return await db.scalar(newer.limit(1)) is not None
