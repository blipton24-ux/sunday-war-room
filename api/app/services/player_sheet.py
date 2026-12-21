"""The player sheet's extra facts (ADR-150): his season week by week, the next four weeks with
how easy each defense is against his position, and how much he plays.

Everything comes from stored tables: nflverse weekly stats (scored with the league's rules),
play-by-play red-zone counts, the schedule and the rest-of-season projections.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from statistics import mean
from typing import Literal

import pandas as pd
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    League,
    NflGame,
    Player,
    PlayerWeekStats,
    PlayerWeekUsage,
    RestOfSeasonProjection,
)
from app.model.scoring import score, scoring_key, stat_position
from app.schemas import GameLine, SeasonOut, UpcomingGame, UsageStat
from app.services.projections import (
    ROS_FALLBACK_VERSION,
    ROS_MODEL_VERSION,
    horizon_key,
    league_horizon,
)

Tier = Literal["easy", "fair", "tough"]

RECENT_GAMES = 3  # "how much he plays" compares his last 3 games with his season
SEASON_WEEKS = 18  # NFL regular season: the sheet's season grid shows every week (ADR-152)
MIN_TEAMS = 6  # fewer defenses with games than this: too early to call one easy or tough


def matchup_tiers(allowed: dict[str, float]) -> dict[str, Tier]:
    """NFL team -> easy, fair or tough for this position: the third of defenses that allow the
    most points a game is easy, the third that allow the least is tough (ADR-150)."""
    if len(allowed) < MIN_TEAMS:
        return {}
    order = sorted(allowed, key=lambda t: -allowed[t])
    third = round(len(order) / 3)
    return {
        t: "easy" if i < third else "tough" if i >= len(order) - third else "fair"
        for i, t in enumerate(order)
    }


def season_rank(totals: dict[str, float], gsis_id: str) -> int | None:
    """His rank by season points among players at his position; a tie shares the better rank."""
    mine = totals.get(gsis_id)
    if mine is None:
        return None
    return 1 + sum(1 for v in totals.values() if v > mine)


UsageRow = tuple[int, float | None, float, float, float]  # week, snap share, carries, targets, rz


def usage_stats(games: list[UsageRow]) -> list[UsageStat]:
    """Snaps, carries, targets and red-zone touches a game: his last 3 games against his season.
    A stat he never records (a kicker's carries, a missing snap share) is left out."""
    if not games:
        return []
    games = sorted(games)
    out = []
    for i, key in enumerate(("snaps", "carries", "targets", "red_zone"), start=1):
        values: list[float] = [float(v) for g in games if (v := g[i]) is not None]
        if not values or not any(values):
            continue
        out.append(
            UsageStat(
                key=key,
                recent=round(mean(values[-RECENT_GAMES:]), 3),
                season=round(mean(values), 3),
            )
        )
    return out


async def season_view(
    db: AsyncSession, league: League, player: Player, week: int, this_week: float | None
) -> SeasonOut:
    """His season before `week`, his rank at his position, the next four weeks and his usage.
    `this_week`: his projection for `week` as the screens show it."""
    before = (PlayerWeekStats.season == league.season, PlayerWeekStats.week < week)
    # His own games by id: nflverse may file him under another position than the platform does.
    mine = (
        (
            await db.scalars(
                select(PlayerWeekStats)
                .where(*before, PlayerWeekStats.gsis_id == player.gsis_id)
                .order_by(PlayerWeekStats.week)
            )
        ).all()
        if player.gsis_id
        else []
    )
    games = [
        GameLine(week=r.week, opponent=r.opponent, points=round(p, 2))
        for r, p in zip(mine, _scored(mine, league), strict=True)
    ]

    # Everyone at his position, for his rank and for how each defense does against it.
    rank: int | None = None
    tiers: dict[str, Tier] = {}
    if player.position:
        same_position = PlayerWeekStats.position == player.position
        pool = (await db.scalars(select(PlayerWeekStats).where(*before, same_position))).all()
        totals: dict[str, float] = defaultdict(float)
        allowed: dict[tuple[str, int], float] = defaultdict(float)
        for r, p in zip(pool, _scored(pool, league), strict=True):
            totals[r.gsis_id] += p
            if r.opponent:
                allowed[(r.opponent, r.week)] += p
        per_team: dict[str, list[float]] = defaultdict(list)
        for (team, _), p in allowed.items():
            per_team[team].append(p)
        tiers = matchup_tiers({t: mean(v) for t, v in per_team.items()})
        if player.gsis_id and games:
            totals[player.gsis_id] = sum(g.points for g in games)
            rank = season_rank(totals, player.gsis_id)

    return SeasonOut(
        games=games,
        stats_through=await db.scalar(select(func.max(PlayerWeekStats.week)).where(*before)),
        bye_week=await _bye_week(db, league.season, player.nfl_team),
        rank=rank,
        coming_up=await _coming_up(db, league, player, week, this_week, tiers),
        usage=await _usage(db, league, player, mine),
    )


def _scored(rows: Sequence[PlayerWeekStats], league: League) -> list[float]:
    """Each stat row's points under the league's rules."""
    if not rows:
        return []
    frame = pd.DataFrame([{**r.stats, "position": stat_position(r.position)} for r in rows])
    return [float(p) for p in score(frame, league.scoring_rules)]


async def _usage(
    db: AsyncSession, league: League, player: Player, mine: Sequence[PlayerWeekStats]
) -> list[UsageStat]:
    if not mine:
        return []
    red_zone = {
        u.week: u.rz_carries + u.rz_targets
        for u in await db.scalars(
            select(PlayerWeekUsage).where(
                PlayerWeekUsage.gsis_id == player.gsis_id,
                PlayerWeekUsage.season == league.season,
            )
        )
    }
    return usage_stats(
        [
            (r.week, r.offense_snap_pct, r.stats.get("carries", 0.0),
             r.stats.get("targets", 0.0), float(red_zone.get(r.week, 0)))
            for r in mine
        ]
    )  # fmt: skip


async def _bye_week(db: AsyncSession, season: int, team: str | None) -> int | None:
    """The regular-season week his NFL team has no game, once the schedule is loaded."""
    if not team:
        return None
    weeks = set(
        await db.scalars(
            select(NflGame.week).where(
                NflGame.season == season,
                NflGame.game_type == "REG",
                or_(NflGame.home == team, NflGame.away == team),
            )
        )
    )
    if not weeks:
        return None
    missing = [w for w in range(1, max(weeks) + 1) if w not in weeks]
    return missing[0] if len(missing) == 1 else None


async def _coming_up(
    db: AsyncSession,
    league: League,
    player: Player,
    week: int,
    this_week: float | None,
    tiers: dict[str, Tier],
) -> list[UpcomingGame]:
    """Every week from this one to the end of the NFL regular season: opponent, his projection
    (weeks inside the fantasy season) and how the defense does against his position. A bye week
    is listed with no opponent."""
    horizon = league_horizon(league, week)
    weeks = list(range(week, SEASON_WEEKS + 1))
    if not weeks or not player.nfl_team:
        return []
    games = {
        g.week: g
        for g in await db.scalars(
            select(NflGame).where(
                NflGame.season == league.season,
                NflGame.week.in_(weeks),
                or_(NflGame.home == player.nfl_team, NflGame.away == player.nfl_team),
            )
        )
    }
    points = await _weekly(db, league, player.id, week, horizon_key(horizon))
    if this_week is not None:
        points[week] = this_week  # the same number the rest of the sheet shows
    out = []
    for w in weeks:
        g = games.get(w)
        if g is None:
            out.append(UpcomingGame(week=w, opponent=None, home=None, points=None, matchup=None))
            continue
        home = g.home == player.nfl_team
        opp = g.away if home else g.home
        pts = points.get(w)
        out.append(
            UpcomingGame(
                week=w,
                opponent=opp,
                home=home,
                points=round(pts, 2) if pts is not None else None,
                matchup=tiers.get(opp),
            )
        )
    return out


async def _weekly(
    db: AsyncSession, league: League, player_id: int, week: int, h_key: str
) -> dict[int, float]:
    """His rest-of-season projection week by week, the ML model's row over 1.0.0's."""
    rows = await db.execute(
        select(RestOfSeasonProjection.weekly)
        .where(
            RestOfSeasonProjection.player_id == player_id,
            RestOfSeasonProjection.season == league.season,
            RestOfSeasonProjection.from_week == week,
            RestOfSeasonProjection.scoring_key
            == (league.scoring_key or scoring_key(league.scoring_rules)),
            RestOfSeasonProjection.horizon_key == h_key,
            RestOfSeasonProjection.model_version.in_((ROS_MODEL_VERSION, ROS_FALLBACK_VERSION)),
        )
        .order_by(RestOfSeasonProjection.model_version == ROS_MODEL_VERSION)
    )
    out: dict[int, float] = {}
    for (weekly,) in rows:
        out.update({int(w["week"]): float(w["points"]) for w in weekly})
    return out
