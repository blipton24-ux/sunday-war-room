"""The history of lineups and the app's calls on them (ADR-156), which grading reads later."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LeagueMembership, NflGame, Player, PlayerWeekStats, RosterEntry
from app.jobs.league_jobs import sync_league_job
from app.jobs.tracking import create_run
from app.services.late_injuries import recompute
from app.services.lineup_log import LoggedLineup, lineup_log, log_lineups
from app.services.projections import compute_projections
from tests.conftest import auth_headers
from tests.integration.test_projections_and_views import BEFORE

pytestmark = pytest.mark.integration
GREAT = {"receptions": 12.0, "receiving_yards": 180.0, "receiving_tds": 2.0}


async def set_stats(db: AsyncSession, player_id: int, stats: dict[str, float]) -> None:
    gsis = await db.scalar(select(Player.gsis_id).where(Player.id == player_id))
    await db.execute(
        update(PlayerWeekStats).where(PlayerWeekStats.gsis_id == gsis).values(stats=stats)
    )
    await db.commit()


async def roster(db: AsyncSession, team_id: int) -> dict[int, RosterEntry]:
    rows = await db.scalars(
        select(RosterEntry).where(RosterEntry.team_id == team_id, RosterEntry.week == 9)
    )
    return {r.player_id: r for r in rows}


async def swap_on_platform(db: AsyncSession, team_id: int, player_in: int, out: int) -> None:
    """The manager makes a swap on Sleeper and the next sync brings the new roster."""
    rows = await roster(db, team_id)
    rows[player_in].slot, rows[player_in].is_starter = rows[out].slot, True
    rows[out].slot, rows[out].is_starter = "BN", False
    await db.commit()


async def kick_off(db: AsyncSession, player_id: int) -> None:
    team = await db.scalar(select(Player.nfl_team).where(Player.id == player_id))
    await db.execute(
        update(NflGame)
        .where((NflGame.home == team) | (NflGame.away == team))
        .values(kickoff_at=datetime.now(UTC) - timedelta(hours=1))
    )
    await db.commit()


@pytest.fixture
async def advised(db: AsyncSession, world: dict[str, Any]) -> dict[str, Any]:
    """The world with one bench receiver far better than the starters: one call to make."""
    league, team = world["league"], world["team"]
    bench = [pid for pid, r in (await roster(db, team.id)).items() if r.slot == "BN"]
    star = await db.scalar(
        select(Player.id).where(Player.id.in_(bench), Player.position == "WR").limit(1)
    )
    assert star is not None
    await set_stats(db, star, GREAT)
    await compute_projections(db, league, 9, now=BEFORE)
    return {**world, "star": star}


async def history(db: AsyncSession, w: dict[str, Any]) -> list[LoggedLineup]:
    return await lineup_log(db, w["team"].id, 9)


def call_for(entry: LoggedLineup, player_id: int) -> dict[str, Any] | None:
    return next((c for c in entry.calls if c["in"] == player_id), None)


async def test_the_lineup_and_the_screens_calls_are_logged(
    db: AsyncSession, advised: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league = advised["league"]
    await log_lineups(db, league, 9)

    h = auth_headers(advised["user"].id)
    screen = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    [entry] = await history(db, advised)
    assert entry.calls == [
        {"slot": s["slot"], "in": s["player_in"]["player_id"],
         "out": s["player_out"]["player_id"], "gain": s["gain"]}
        for s in screen["swaps"]
    ]  # fmt: skip
    assert call_for(entry, advised["star"]) is not None
    assert entry.starters == [
        {"slot": s["slot"], "player_id": s["player_id"]} for s in screen["starters"]
    ]
    assert entry.locked == []


async def test_nothing_is_added_while_nothing_changes(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    await log_lineups(db, advised["league"], 9)
    await log_lineups(db, advised["league"], 9)
    assert len(await history(db, advised)) == 1


async def test_a_swap_the_manager_makes_is_added_and_the_call_is_kept(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    league, star = advised["league"], advised["star"]
    await log_lineups(db, league, 9)
    [before] = await history(db, advised)
    call = call_for(before, star)
    assert call is not None
    await swap_on_platform(db, advised["team"].id, star, call["out"])

    await log_lineups(db, league, 9)
    first, last = await history(db, advised)
    assert first == before
    assert star in {s["player_id"] for s in last.starters} and call_for(last, star) is None


async def test_a_call_the_app_takes_back_is_seen_to_go(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    league = advised["league"]
    await log_lineups(db, league, 9)
    await set_stats(db, advised["star"], {"receptions": 0.0})
    await compute_projections(db, league, 9, now=BEFORE)

    await log_lineups(db, league, 9)
    first, last = await history(db, advised)
    assert call_for(first, advised["star"]) and not call_for(last, advised["star"])


async def test_who_was_locked_is_logged(db: AsyncSession, advised: dict[str, Any]) -> None:
    """Tells a call that ended at kickoff from one the app took back."""
    await log_lineups(db, advised["league"], 9)
    await kick_off(db, advised["star"])

    await log_lineups(db, advised["league"], 9)
    _, last = await history(db, advised)
    assert advised["star"] in last.locked and call_for(last, advised["star"]) is None


async def test_a_week_long_over_is_left_alone(db: AsyncSession, advised: dict[str, Any]) -> None:
    """After the season the sync runs as week 1 again, with today's roster."""
    long_ago = datetime.now(UTC) - timedelta(days=60)
    await db.execute(update(NflGame).values(kickoff_at=long_ago))
    await db.commit()
    await log_lineups(db, advised["league"], 9)
    assert await history(db, advised) == []


async def test_every_league_sync_logs_the_lineup(
    db: AsyncSession, advised: dict[str, Any], ctx: dict[str, Any]
) -> None:
    league = advised["league"]
    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)
    [entry] = await history(db, advised)
    assert call_for(entry, advised["star"]) is not None


async def test_a_game_day_injury_change_logs_the_new_advice(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    await log_lineups(db, advised["league"], 9)
    star = await db.get(Player, advised["star"])
    assert star is not None
    star.gameday_status, star.gameday_season, star.gameday_week = "Out", 2026, 9
    await db.commit()

    await recompute(db, 2026, 9, {star.id})
    first, last = await history(db, advised)
    assert call_for(first, star.id) and not call_for(last, star.id)


async def test_picking_a_team_logs_the_lineup_it_then_shows(
    db: AsyncSession, advised: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """The first sync finishes before the user says which team is theirs."""
    league = advised["league"]
    await db.execute(update(LeagueMembership).values(my_team_id=None))
    await db.commit()
    await log_lineups(db, league, 9)
    assert await history(db, advised) == []

    resp = await client.patch(
        f"/api/v1/leagues/{league.id}", json={"my_team_id": advised["team"].id},
        headers=auth_headers(advised["user"].id),
    )  # fmt: skip
    assert resp.status_code == 200
    assert len(await history(db, advised)) == 1


async def test_a_failure_to_log_never_fails_the_sync(
    db: AsyncSession, advised: dict[str, Any], ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def boom(*args: Any, **kwargs: Any) -> int:
        raise RuntimeError("no lineup today")

    monkeypatch.setattr("app.services.lineup_log.lineup_view", boom)
    league = advised["league"]
    run = await create_run(db, "sync_league", league_id=league.id)
    result = await sync_league_job(ctx, run.id, league.id)
    assert result["computed"] > 0 and await history(db, advised) == []
