"""Saving the app's lineup calls (ADR-156): the last suggestion before each kickoff is kept."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import NflGame, Player, PlayerWeekStats, RosterEntry
from app.jobs.league_jobs import sync_league_job
from app.jobs.tracking import create_run
from app.services.late_injuries import recompute
from app.services.lineup_calls import record_calls, saved_calls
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


async def test_the_lineup_screens_calls_are_saved(
    db: AsyncSession, advised: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, team = advised["league"], advised["team"]
    await record_calls(db, league, 9)

    h = auth_headers(advised["user"].id)
    screen = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    shown = {(s["player_in"]["player_id"], s["player_out"]["player_id"], s["gain"])
             for s in screen["swaps"]}  # fmt: skip
    calls = await saved_calls(db, team.id, 9)
    assert {(c.player_in, c.player_out, c.gain) for c in calls} == shown
    assert advised["star"] in {c.player_in for c in calls}
    assert not any(c.made for c in calls)


async def star_call(db: AsyncSession, advised: dict[str, Any]) -> Any:
    calls = await saved_calls(db, advised["team"].id, 9)
    return next((c for c in calls if c.player_in == advised["star"]), None)


async def test_a_call_the_app_takes_back_is_dropped(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    league = advised["league"]
    await record_calls(db, league, 9)
    assert await star_call(db, advised) is not None
    await set_stats(db, advised["star"], {"receptions": 0.0})
    await compute_projections(db, league, 9, now=BEFORE)

    await record_calls(db, league, 9)
    assert await star_call(db, advised) is None


async def test_a_call_the_manager_made_stays(db: AsyncSession, advised: dict[str, Any]) -> None:
    """Once the swap is made the screen stops showing it; the record must not lose it."""
    league, team = advised["league"], advised["team"]
    await record_calls(db, league, 9)
    before = await star_call(db, advised)
    await swap_on_platform(db, team.id, before.player_in, before.player_out)

    await record_calls(db, league, 9)
    after = await star_call(db, advised)
    assert (after.player_out, after.gain, after.made) == (before.player_out, before.gain, True)


async def test_a_call_is_fixed_once_a_player_in_it_kicks_off(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    league = advised["league"]
    await record_calls(db, league, 9)
    before = await star_call(db, advised)
    await kick_off(db, before.player_in)

    await record_calls(db, league, 9)  # he is locked on the bench: no longer suggested
    assert await star_call(db, advised) == before and not before.made


async def test_starting_him_over_the_other_calls_player_counts_for_that_player(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    """Two calls stand; the manager starts the first player over the starter the second named."""
    league, team = advised["league"], advised["team"]
    rows = await roster(db, team.id)
    bench = [pid for pid, r in rows.items() if r.slot == "BN" and pid != advised["star"]]
    second = await db.scalar(
        select(Player.id).where(Player.id.in_(bench), Player.position == "WR").limit(1)
    )
    assert second is not None
    await set_stats(db, second, {**GREAT, "receiving_tds": 1.0})
    await compute_projections(db, league, 9, now=BEFORE)
    await record_calls(db, league, 9)
    calls = {c.player_in: c for c in await saved_calls(db, team.id, 9)}
    first_out, second_out = calls[advised["star"]].player_out, calls[second].player_out
    assert second_out is not None
    await swap_on_platform(db, team.id, advised["star"], second_out)

    await record_calls(db, league, 9)
    after = {c.player_in: c for c in await saved_calls(db, team.id, 9)}
    assert after[advised["star"]].made and after[advised["star"]].player_out == second_out
    assert not after[second].made and after[second].player_out == first_out


async def test_starting_him_over_a_player_the_app_never_named_drops_the_call(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    """Nobody knows whose place he took from the app's point of view: no made-up record."""
    league, team = advised["league"], advised["team"]
    await record_calls(db, league, 9)
    before = await star_call(db, advised)
    named = {c.player_out for c in await saved_calls(db, team.id, 9)}
    other = next(pid for pid, r in (await roster(db, team.id)).items()
                 if r.is_starter and pid not in named)  # fmt: skip
    await swap_on_platform(db, team.id, before.player_in, other)

    await record_calls(db, league, 9)
    assert await star_call(db, advised) is None


async def test_a_reversed_call_replaces_the_one_that_was_made(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    """He was started on the app's call, then news made the app want him benched again."""
    league, team = advised["league"], advised["team"]
    await record_calls(db, league, 9)
    before = await star_call(db, advised)
    await swap_on_platform(db, team.id, before.player_in, before.player_out)
    await record_calls(db, league, 9)
    await set_stats(db, advised["star"], {"receptions": 0.0})
    await compute_projections(db, league, 9, now=BEFORE)

    await record_calls(db, league, 9)
    assert await star_call(db, advised) is None
    calls = await saved_calls(db, team.id, 9)
    assert any(c.player_out == advised["star"] and not c.made for c in calls)


async def test_every_league_sync_saves_the_calls(
    db: AsyncSession, advised: dict[str, Any], ctx: dict[str, Any]
) -> None:
    league = advised["league"]
    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)
    assert await star_call(db, advised) is not None


async def test_a_game_day_injury_change_updates_the_calls(
    db: AsyncSession, advised: dict[str, Any]
) -> None:
    league = advised["league"]
    await record_calls(db, league, 9)
    star = await db.get(Player, advised["star"])
    assert star is not None
    star.gameday_status, star.gameday_season, star.gameday_week = "Out", 2026, 9
    await db.commit()

    await recompute(db, 2026, 9, {star.id})
    assert await star_call(db, advised) is None


async def test_a_failure_to_save_calls_never_fails_the_sync(
    db: AsyncSession, advised: dict[str, Any], ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def boom(*args: Any, **kwargs: Any) -> int:
        raise RuntimeError("no lineup today")

    monkeypatch.setattr("app.services.lineup_calls.lineup_view", boom)
    league = advised["league"]
    run = await create_run(db, "sync_league", league_id=league.id)
    result = await sync_league_job(ctx, run.id, league.id)
    assert result["computed"] > 0
