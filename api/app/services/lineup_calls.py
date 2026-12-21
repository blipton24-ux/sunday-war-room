"""The app's own lineup calls, saved so they can be graded later (ADR-156).

The Lineup screen works its calls out on each request and keeps nothing. Its inputs (rosters,
projections, statuses) only change in worker jobs, so recording right after those jobs keeps every
call the screen could have shown.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, LineupCall, Player, RosterEntry
from app.logging import get_logger
from app.schemas import LineupOut
from app.services.projections import has_kicked_off, week_games
from app.services.views import lineup_view

log = get_logger("lineup_calls")


@dataclass(frozen=True)
class SavedCall:
    player_in: int
    player_out: int | None  # None: the slot was empty
    slot: str
    gain: float
    made: bool  # the week's roster starts `player_in` and no longer starts `player_out`


async def saved_calls(db: AsyncSession, team_id: int, week: int) -> list[SavedCall]:
    rows = await db.scalars(
        select(LineupCall)
        .where(LineupCall.team_id == team_id, LineupCall.week == week)
        .order_by(LineupCall.gain.desc(), LineupCall.id)
    )
    starting = set(
        await db.scalars(
            select(RosterEntry.player_id).where(
                RosterEntry.team_id == team_id,
                RosterEntry.week == week,
                RosterEntry.is_starter.is_(True),
            )
        )
    )
    return [
        SavedCall(r.player_in_id, r.player_out_id, r.slot, r.gain,
                  r.player_in_id in starting and r.player_out_id not in starting)
        for r in rows
    ]  # fmt: skip


async def record_calls(
    db: AsyncSession, league: League, week: int, *, now: datetime | None = None
) -> int:
    """Save the current calls of every followed team in `league`; returns how many stand now.
    The caller commits."""
    now = now or datetime.now(UTC)
    memberships = (
        await db.scalars(
            select(LeagueMembership).where(
                LeagueMembership.league_id == league.id, LeagueMembership.my_team_id.is_not(None)
            )
        )
    ).all()
    saved = 0
    for m in {m.my_team_id: m for m in memberships}.values():
        assert m.my_team_id is not None
        saved += await _record_team(db, league, m, m.my_team_id, week, now)
    return saved


async def record_calls_safely(db: AsyncSession, league: League, week: int) -> None:
    """`record_calls` for jobs: a failure is logged and undone on its own (a savepoint), so it
    never fails a sync or an injury update."""
    league_id = league.id  # read now: an error can expire the object
    try:
        async with db.begin_nested():
            saved = await record_calls(db, league, week)
    except Exception as exc:
        log.warning("lineup_calls_failed", league_id=league_id, week=week, error=str(exc))
    else:
        log.info("lineup_calls_saved", league_id=league_id, week=week, calls=saved)
    await db.commit()


async def _record_team(
    db: AsyncSession, league: League, m: LeagueMembership, team_id: int, week: int, now: datetime
) -> int:
    lineup = await lineup_view(db, league, m, week, with_outlook=False)
    await _settle(db, league, team_id, week, lineup, now)
    for s in lineup.swaps:
        stmt = insert(LineupCall).values(
            team_id=team_id, week=week, slot=s.slot, player_in_id=s.player_in.player_id,
            player_out_id=s.player_out.player_id if s.player_out else None,
            gain=s.gain, first_at=now, last_at=now,
        )  # fmt: skip
        await db.execute(
            stmt.on_conflict_do_update(
                index_elements=[LineupCall.team_id, LineupCall.week, LineupCall.player_in_id],
                set_={k: getattr(stmt.excluded, k)
                      for k in ("slot", "player_out_id", "gain", "last_at")},
            )
        )  # fmt: skip
    return len(lineup.swaps)


async def _settle(
    db: AsyncSession, league: League, team_id: int, week: int, lineup: LineupOut, now: datetime
) -> None:
    """Decide what happens to saved calls the app no longer suggests. A call disappears from the
    screen for three reasons: the manager made it (keep), a player in it kicked off (keep, it can't
    change any more), or the app changed its mind (drop)."""
    rows = (
        await db.scalars(
            select(LineupCall)
            .where(LineupCall.team_id == team_id, LineupCall.week == week)
            .order_by(LineupCall.gain.desc(), LineupCall.id)
        )
    ).all()
    starting = {ln.player_id for ln in lineup.starters}
    suggested_in = {s.player_in.player_id for s in lineup.swaps}
    suggested_out = {s.player_out.player_id for s in lineup.swaps if s.player_out}
    started = await _kicked_off(db, league, week, rows, now)
    # Starters a call named who were benched for someone other than that call's own player.
    benched = [r.player_out_id for r in rows if r.player_out_id is not None
               and r.player_out_id not in starting and r.player_in_id not in starting]  # fmt: skip

    for r in rows:
        if r.player_in_id in suggested_in:
            continue  # refreshed by the caller
        if r.player_in_id not in starting:
            if not {r.player_in_id, r.player_out_id} & started:
                await db.delete(r)
        elif r.player_in_id in suggested_out:
            await db.delete(r)  # made, then reversed
        elif r.player_out_id in starting:
            # He was started, but over someone else: pair him with another call's starter, or
            # drop the call rather than guess whose place he took.
            if benched:
                r.player_out_id = benched.pop(0)
            else:
                await db.delete(r)
    await db.flush()


async def _kicked_off(
    db: AsyncSession, league: League, week: int, rows: Sequence[LineupCall], now: datetime
) -> set[int | None]:
    ids = {r.player_in_id for r in rows} | {r.player_out_id for r in rows if r.player_out_id}
    if not ids:
        return set()
    games = await week_games(db, league.season, week)
    players = await db.scalars(select(Player).where(Player.id.in_(ids)))
    return {p.id for p in players if has_kicked_off(games.get(p.nfl_team or ""), now)}
