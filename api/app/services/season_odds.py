"""Playoff and title odds for a league: gather, simulate, save, read (P5).

The sync job works them out; screens only read what is saved. The simulation itself is
`app/model/season_sim.py`.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict, fields

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import SeasonRules
from app.db.models import (
    League,
    LeagueSchedule,
    Matchup,
    Player,
    Projection,
    SeasonOdds,
    Team,
)
from app.logging import get_logger
from app.model.distribution import load_ranges
from app.model.injury_rates import load_injury_rates
from app.model.ml.train import METHOD_VERSION
from app.model.scoring import scoring_key
from app.model.season_sim import (
    STRENGTH_SD,
    Result,
    SimPlayer,
    SimTeam,
    SimulationRefused,
    TeamOdds,
    simulate_season,
)
from app.services.projections import league_horizon
from app.services.versions import CURRENT_VERSION
from app.services.waivers import league_rosters, weekly_points

log = get_logger("season_odds")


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


def _row(odds: TeamOdds) -> dict[str, object]:
    return {
        "playoffs": odds.playoffs,
        "title": odds.title,
        "bye": odds.bye,
        "expected_wins": odds.expected_wins,
        "seeds": list(odds.seeds),
        "games": [asdict(g) for g in odds.games],
        "reason": None,
    }


async def compute_season_odds(db: AsyncSession, league: League, week: int) -> int:
    """Work out and save this week's odds for every team. Returns the teams saved; 0 while
    there is nothing to work them out from."""
    teams = list(await db.scalars(select(Team).where(Team.league_id == league.id)))
    rules = league_rules(league)
    current = first_unplayed_week(rules, teams, week)
    sim_teams = await _sim_teams(db, league, teams, week)
    if not any(t.players for t in sim_teams):
        return 0
    schedule = [
        (s.week, s.home_team_id, s.away_team_id)
        for s in await db.scalars(
            select(LeagueSchedule).where(LeagueSchedule.league_id == league.id)
        )
    ]
    played = await _played(db, league, current, rules.start_week)

    empty = dict.fromkeys(("playoffs", "title", "bye", "expected_wins", "seeds", "games"))
    rows: dict[int, dict[str, object]]
    try:
        result = await asyncio.to_thread(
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
        )
        rows = {team_id: _row(odds) for team_id, odds in result.items()}
    except SimulationRefused as exc:
        rows = {t.id: {**empty, "reason": str(exc)[:200]} for t in teams}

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


async def season_odds_safely(db: AsyncSession, league: League, week: int) -> None:
    """`compute_season_odds` for the sync: a failure is logged, never passed on."""
    league_id = league.id  # read now: a rollback expires the object
    try:
        saved = await compute_season_odds(db, league, week)
    except Exception as exc:
        log.warning("season_odds_failed", league_id=league_id, week=week, error=str(exc))
        await db.rollback()
        await db.refresh(league)
    else:
        log.info("season_odds_computed", league_id=league_id, week=week, teams=saved)


async def saved_odds(db: AsyncSession, team_id: int, week: int) -> SeasonOdds | None:
    return await db.scalar(
        select(SeasonOdds).where(SeasonOdds.team_id == team_id, SeasonOdds.week == week)
    )
