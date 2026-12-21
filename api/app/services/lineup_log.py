"""A history of each followed team's lineup and the calls the app made on it (ADR-156).

The Lineup screen works its calls out on each request and keeps nothing. Its inputs (rosters,
projections, statuses) only change in worker jobs, so logging right after those jobs keeps every
call the screen could have shown. Only facts are stored, and nothing is ever changed or removed:
whether a call was made, taken back or overtaken is decided when grading, from the whole history.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, LineupSnapshot, NflGame
from app.logging import get_logger
from app.services.views import lineup_view

log = get_logger("lineup_log")
# After the season a sync runs as week 1 with today's roster (jobs.season_week): a week this long
# past its last kickoff has nothing left to log.
WEEK_OVER = timedelta(days=2)


@dataclass(frozen=True)
class LoggedLineup:
    taken_at: datetime
    starters: list[dict[str, Any]]  # {slot, player_id}
    calls: list[dict[str, Any]]  # {slot, in, out, gain}; out is None for an empty slot
    locked: list[int]  # rostered players whose game had started


async def lineup_log(db: AsyncSession, team_id: int, week: int) -> list[LoggedLineup]:
    """Oldest first."""
    rows = await db.scalars(
        select(LineupSnapshot)
        .where(LineupSnapshot.team_id == team_id, LineupSnapshot.week == week)
        .order_by(LineupSnapshot.id)
    )
    return [LoggedLineup(r.taken_at, r.starters, r.calls, r.locked) for r in rows]


async def lineup_logs(
    db: AsyncSession, team_id: int, through: int
) -> dict[int, list[LoggedLineup]]:
    """`lineup_log` for every week up to `through` in one query: week -> oldest first."""
    out: dict[int, list[LoggedLineup]] = defaultdict(list)
    for r in await db.scalars(
        select(LineupSnapshot)
        .where(LineupSnapshot.team_id == team_id, LineupSnapshot.week <= through)
        .order_by(LineupSnapshot.id)
    ):
        out[r.week].append(LoggedLineup(r.taken_at, r.starters, r.calls, r.locked))
    return out


async def log_lineups(db: AsyncSession, league: League, week: int) -> int:
    """Add a snapshot for every followed team in `league` whose lineup, calls or locked players
    changed; returns how many were added. The caller commits."""
    last_kickoff = await db.scalar(
        select(func.max(NflGame.kickoff_at)).where(
            NflGame.season == league.season, NflGame.week == week
        )
    )
    if last_kickoff is not None and last_kickoff < datetime.now(UTC) - WEEK_OVER:
        return 0
    memberships = (
        await db.scalars(
            select(LeagueMembership).where(
                LeagueMembership.league_id == league.id, LeagueMembership.my_team_id.is_not(None)
            )
        )
    ).all()
    added = 0
    for team_id, m in {m.my_team_id: m for m in memberships}.items():
        assert team_id is not None
        lineup = await lineup_view(db, league, m, week, with_outlook=False)
        now = LoggedLineup(
            taken_at=datetime.now(UTC),
            starters=[{"slot": p.slot, "player_id": p.player_id} for p in lineup.starters],
            calls=[{"slot": s.slot, "in": s.player_in.player_id,
                    "out": s.player_out.player_id if s.player_out else None, "gain": s.gain}
                   for s in lineup.swaps],
            locked=sorted(p.player_id for p in lineup.starters + lineup.bench
                          if p.game_status in ("in_progress", "final")),
        )  # fmt: skip
        before = (await lineup_log(db, team_id, week))[-1:]
        if before and _state(before[0]) == _state(now):
            continue
        db.add(LineupSnapshot(team_id=team_id, week=week, **asdict(now)))
        added += 1
    await db.flush()
    return added


def _state(entry: LoggedLineup) -> tuple[Any, ...]:
    return entry.starters, entry.calls, entry.locked


async def log_lineups_safely(db: AsyncSession, league: League, week: int) -> None:
    """`log_lineups` for callers with other work to protect: a failure is logged and undone on its
    own (a savepoint), so it never fails a sync, an injury update or picking a team."""
    league_id = league.id  # read now: an error can expire the object
    try:
        async with db.begin_nested():
            added = await log_lineups(db, league, week)
    except Exception as exc:
        log.warning("lineup_log_failed", league_id=league_id, week=week, error=str(exc))
    else:
        if added:
            log.info("lineup_logged", league_id=league_id, week=week, teams=added)
    await db.commit()
