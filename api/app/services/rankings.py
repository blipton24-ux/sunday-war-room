"""Rankings (P4 step 13d, owner 2026-12-16): every projected player in a league, ranked.

Rest of season: by points per week over the last starter league-wide at his position
(ADR-077), so positions compare on one scale. This week: by this week's projection. Each
player carries his rank within his position and the fantasy team that has him (None: free
agent). Positions are filtered on the screen. This week also carries each player's game state and
points scored so far (owner, 2026-12-20): the screen shows scored for games that have started
and the projection for the rest, still ordered by projection.

Rest of season also gets a 0-100 value (owner, 2026-12-16, ADR-090, curve changed by ADR-091):
the best edge over the last starter is 100, on an S-curve whose middle sits a quarter of the best
edge above the last starter. The good players fall on its steep part and stay spread out; players
below the last starter fall gradually toward 0 instead of all being 0.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, Matchup, Player, Team
from app.model.lineup import ELIGIBLE
from app.model.rest_of_season import single_week
from app.model.value import starting_slots
from app.schemas import RankedPlayer, RankingsOut
from app.services.projections import league_horizon
from app.services.views import _my_team_id, _resolve_week, _row_points, load_week, player_line
from app.services.waivers import (
    WaiverHorizon,
    last_starters,
    league_rosters,
    over_last_starter,
    player_ref,
    weekly_points,
)


async def rankings_view(
    db: AsyncSession, league: League, m: LeagueMembership, which: WaiverHorizon
) -> RankingsOut:
    week = _resolve_week(league, None)
    horizon = league_horizon(league, week) if which == "ros" else single_week(week)
    points = await weekly_points(db, league, week, horizon, which)
    levels = await last_starters(db, league, points, horizon)
    usable = {pos for slot in starting_slots(league.roster_slots) for pos in ELIGIBLE[slot]}
    players = (
        await db.scalars(
            select(Player).where(Player.id.in_(list(points)), Player.position.in_(usable))
        )
    ).all()
    owner = {e.player_id: e.team_id for e in await league_rosters(db, league.id, week)}
    teams = {
        t.id: t.name for t in await db.scalars(select(Team).where(Team.league_id == league.id))
    }
    my_id = _my_team_id(m)
    total = horizon.total_weight or 1.0

    rows = []
    for p in players:
        per_week = sum(points[p.id].get(w, 0.0) * wt for w, wt in horizon.weights.items()) / total
        over = over_last_starter(levels, p.position, per_week)
        key = over if which == "ros" and over is not None else per_week
        rows.append((key, per_week, over, p))
    rows.sort(key=lambda r: (-r[0], -r[1], r[3].name))

    best = rows[0][2] if which == "ros" and rows and rows[0][2] is not None else None
    games = await week_games_state(db, league, week, players) if which == "week" else {}
    seen: dict[str, int] = {}
    out = []
    for _, per_week, over, p in rows:
        pos = p.position or ""
        seen[pos] = seen.get(pos, 0) + 1
        team_id = owner.get(p.id)
        state, scored = games.get(p.id, (None, None))
        out.append(
            RankedPlayer(
                player=player_ref(p),
                position_rank=seen[pos],
                points_per_week=round(per_week, 2),
                over_last_starter=over,
                value=value(over, best),
                team_name=teams.get(team_id) if team_id is not None else None,
                is_mine=team_id is not None and team_id == my_id,
                game_state=state,
                scored=scored,
            )
        )
    return RankingsOut(
        league_id=league.id,
        week=week,
        horizon=which,
        horizon_weeks=list(horizon.weeks),
        players=out,
        ready=bool(out),
    )


GameState = Literal["upcoming", "live", "final"]
STATES: dict[str, GameState] = {"upcoming": "upcoming", "in_progress": "live", "final": "final"}


async def week_games_state(
    db: AsyncSession, league: League, week: int, players: Sequence[Player]
) -> dict[int, tuple[GameState | None, float | None]]:
    """Each player's game state and points so far this week (owner, 2026-12-20), read the way
    Lineup and Matchup read them: the platform's points from every matchup row of the week for
    rostered players, nflverse's once its stats are published (free agents too)."""
    w = await load_week(db, league, week, {p.id for p in players}, notes=False)
    for row in await db.scalars(
        select(Matchup).where(Matchup.league_id == league.id, Matchup.week == week)
    ):
        w.live_points.update(_row_points(row))
    out: dict[int, tuple[GameState | None, float | None]] = {}
    for p in players:
        ln = player_line(w, p.id, "")
        state = STATES.get(ln.game_status)  # a bye: None
        scored = ln.actual_points if ln.actual_points is not None else ln.live_points
        out[p.id] = (state, None if state in (None, "upcoming") else scored)
    return out


# The S-curve's middle and width as shares of the best edge, so each league's curve fits its own
# scoring: in a half-PPR league with a best edge of 11.7 points a week, the middle is 2.9 points
# above the last starter (who lands near 35) and the width 3.9 points (ADR-091).
MIDDLE_SHARE = 0.25
WIDTH_SHARE = 1 / 3


def value(edge: float | None, best: float | None) -> int | None:
    """0-100 on an S-curve: the best edge over the last starter is 100 (ADR-091)."""
    if edge is None or best is None or best <= 0:
        return None
    middle, width = MIDDLE_SHARE * best, WIDTH_SHARE * best

    def s_curve(x: float) -> float:
        return 1 / (1 + math.exp(-(x - middle) / width))

    return round(100 * s_curve(edge) / s_curve(best))
