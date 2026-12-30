"""Saved playoff and title odds (P5 steps 5 and 6): sync job to Home."""

import asyncio
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.base import Bracket, BracketGame
from app.db.models import (
    League,
    LeagueSchedule,
    RestOfSeasonProjection,
    SeasonOdds,
    SyncRun,
    Team,
)
from app.model.season_sim import SimulationRefused
from app.services import home, season_odds
from app.services.projections import compute_rest_of_season, projection_pool
from tests.conftest import auth_headers

pytestmark = pytest.mark.integration


async def saved(db: AsyncSession, league_id: int) -> list[SeasonOdds]:
    rows = await db.scalars(
        select(SeasonOdds).where(SeasonOdds.league_id == league_id).order_by(SeasonOdds.team_id)
    )
    return list(rows)


async def forget(db: AsyncSession) -> None:
    """The fixtures run a real sync, which already saves odds."""
    await db.execute(delete(SeasonOdds))
    await db.commit()


async def home_odds(client: httpx.AsyncClient, user_id: int) -> Any:
    body = (await client.get("/api/v1/home", headers=auth_headers(user_id))).json()
    return body["leagues"][0]["gauges"]["odds"]


async def test_odds_are_saved_for_every_team_and_stay_the_same(
    db: AsyncSession, projected: dict[str, Any]
) -> None:
    league = projected["league"]
    teams = len((await db.scalars(select(Team).where(Team.league_id == league.id))).all())

    assert await season_odds.compute_season_odds(db, league, 9) == teams
    first = {r.team_id: (r.playoffs, r.title) for r in await saved(db, league.id)}
    assert len(first) == teams
    assert sum(p for p, _ in first.values() if p is not None) == pytest.approx(8)
    assert sum(t for _, t in first.values() if t is not None) == pytest.approx(1)

    await season_odds.compute_season_odds(db, league, 9)  # same week again: same rows
    for row in await saved(db, league.id):
        await db.refresh(row)
    assert {r.team_id: (r.playoffs, r.title) for r in await saved(db, league.id)} == first
    row = (await saved(db, league.id))[0]
    assert row.week == 9 and row.reason is None and row.result is None
    assert row.expected_wins is not None and row.seeds and row.games


async def test_an_unsupported_league_saves_why(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league = projected["league"]
    league.season_rules = {**league.season_rules, "unsupported": "home team bonus"}
    await db.commit()

    await season_odds.compute_season_odds(db, league, 9)

    rows = await saved(db, league.id)
    assert rows and all(r.playoffs is None and r.title is None for r in rows)
    assert rows[0].reason == "we don't support this league's home team bonus yet"
    odds = await home_odds(client, projected["user"].id)
    assert odds["playoffs"] is None and odds["reason"] == rows[0].reason


async def test_nothing_is_saved_without_projections(
    db: AsyncSession, world: dict[str, Any]
) -> None:
    await forget(db)
    await db.execute(delete(RestOfSeasonProjection))
    await db.commit()

    assert await season_odds.compute_season_odds(db, world["league"], 9) == 0
    assert await saved(db, world["league"].id) == []


async def test_home_reads_my_teams_odds(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, team, user = projected["league"], projected["team"], projected["user"]
    await forget(db)
    assert await home_odds(client, user.id) is None  # not calculated yet
    await season_odds.compute_season_odds(db, league, 9)

    odds = await home_odds(client, user.id)

    [mine] = [r for r in await saved(db, league.id) if r.team_id == team.id]
    assert odds == {
        "playoffs": mine.playoffs,
        "title": mine.title,
        "in_playoffs": False,
        "result": None,
        "out_round": None,
        "reason": None,
        "off_season": False,
    }


async def test_a_failure_never_reaches_the_caller(
    db: AsyncSession, projected: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: Any, **__: Any) -> Any:
        raise RuntimeError("no odds today")

    monkeypatch.setattr(season_odds, "simulate_season", broken)
    league = projected["league"]
    await forget(db)

    await season_odds.season_odds_safely(db, league, 9)

    assert await saved(db, league.id) == []
    assert league.name  # still readable: nothing was rolled back under the caller


async def test_home_still_shows_when_the_odds_cannot_be_read(
    projected: dict[str, Any], client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: Any) -> Any:
        raise SQLAlchemyError("no such table")

    monkeypatch.setattr(home, "saved_odds", broken)

    assert await home_odds(client, projected["user"].id) is None


async def test_in_the_playoffs_the_real_bracket_decides_who_is_out(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league = projected["league"]
    league.season_rules = {**league.season_rules, "playoff_week_start": 9}
    await db.commit()
    # a season ending three weeks from now needs its own rest-of-season projections
    await compute_rest_of_season(db, league, 9, await projection_pool(db, league, 9))
    teams = list(
        await db.scalars(select(Team).where(Team.league_id == league.id).order_by(Team.id))
    )
    ext = [t.external_id for t in teams]  # seeded in this order; 8 make it
    pairs = [(0, 7), (3, 4), (2, 5), (1, 6)]
    bracket = Bracket(
        tuple(BracketGame(1, ext[a], ext[b], ext[a]) for a, b in pairs),
        {external: seed for seed, external in enumerate(ext, start=1)},
    )

    assert await season_odds.compute_season_odds(db, league, 9, bracket) == 12

    rows = {r.team_id: r for r in await saved(db, league.id)}
    out = [(rows[t.id].result, rows[t.id].out_round) for t in teams]
    assert out[:4] == [(None, None)] * 4
    assert out[4:8] == [("knocked", 1)] * 4
    assert out[8:] == [("missed", None)] * 4
    assert sum(rows[t.id].title or 0 for t in teams[:4]) == pytest.approx(1)
    assert (await home_odds(client, projected["user"].id))["in_playoffs"] is True


async def in_playoffs_from_week_9(db: AsyncSession, league: League) -> list[Team]:
    league.season_rules = {**league.season_rules, "playoff_week_start": 9}
    await db.commit()
    await compute_rest_of_season(db, league, 9, await projection_pool(db, league, 9))
    return list(await db.scalars(select(Team).where(Team.league_id == league.id).order_by(Team.id)))


async def test_results_still_show_when_the_bracket_does_not_fit(
    db: AsyncSession, projected: dict[str, Any]
) -> None:
    league = projected["league"]
    teams = await in_playoffs_from_week_9(db, league)
    ext = [t.external_id for t in teams]
    pairs = [(0, 1), (2, 3), (4, 5), (6, 7)]  # not how seeds pair
    bracket = Bracket(
        tuple(BracketGame(1, ext[a], ext[b], ext[a]) for a, b in pairs),
        {external: seed for seed, external in enumerate(ext, start=1)},
    )

    await season_odds.compute_season_odds(db, league, 9, bracket)

    rows = {r.team_id: r for r in await saved(db, league.id)}
    assert "bracket" in (rows[teams[0].id].reason or "")
    assert rows[teams[0].id].title is None and rows[teams[0].id].result is None
    assert (rows[teams[1].id].result, rows[teams[1].id].out_round) == ("knocked", 1)
    assert rows[teams[8].id].result == "missed"


async def test_an_older_week_is_never_written_over(
    db: AsyncSession, projected: dict[str, Any]
) -> None:
    league, team = projected["league"], projected["team"]
    await forget(db)
    db.add(SeasonOdds(league_id=league.id, team_id=team.id, week=14, title=0.5))
    await db.commit()

    assert await season_odds.compute_season_odds(db, league, 9) == 0
    assert [(r.week, r.title) for r in await saved(db, league.id)] == [(14, 0.5)]


async def test_after_the_season_home_keeps_only_a_settled_result(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, team, user = projected["league"], projected["team"], projected["user"]
    await forget(db)
    await season_odds.compute_season_odds(db, league, 9)
    league.off_season = True  # the NFL season is over
    await db.commit()

    odds = await home_odds(client, user.id)
    assert odds["off_season"] is True and odds["playoffs"] is None

    [mine] = [r for r in await saved(db, league.id) if r.team_id == team.id]
    mine.result = "champion"
    await db.commit()
    odds = await home_odds(client, user.id)
    assert (odds["result"], odds["off_season"]) == ("champion", True)


async def test_a_finished_season_with_nothing_saved_is_just_the_record(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, user = projected["league"], projected["user"]
    await forget(db)
    league.off_season = True
    await db.commit()

    assert (await home_odds(client, user.id))["off_season"] is True


@pytest.mark.parametrize(("status", "shown"), [("done", False), ("running", True)])
async def test_odds_older_than_the_last_finished_sync_are_not_current(
    db: AsyncSession,
    projected: dict[str, Any],
    client: httpx.AsyncClient,
    status: str,
    shown: bool,
) -> None:
    league, user = projected["league"], projected["user"]
    await forget(db)
    await season_odds.compute_season_odds(db, league, 9)
    later = datetime.now(UTC) + timedelta(hours=1)
    db.add(SyncRun(kind="sync_league", league_id=league.id, status=status, started_at=later))
    await db.commit()

    odds = await home_odds(client, user.id)

    assert ((odds or {}).get("playoffs") is not None) is shown


async def test_in_the_playoffs_with_nothing_saved_home_says_so(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league = projected["league"]
    await forget(db)
    league.season_rules = {**league.season_rules, "playoff_week_start": 9}
    await db.commit()

    odds = await home_odds(client, projected["user"].id)

    assert odds["in_playoffs"] is True and odds["title"] is None


# --------------------------------------------------------------------------- second review
async def settle(db: AsyncSession, team_id: int, week: int, **values: Any) -> None:
    row = await db.scalar(
        select(SeasonOdds).where(SeasonOdds.team_id == team_id, SeasonOdds.week == week)
    )
    assert row is not None
    for name, value in values.items():
        setattr(row, name, value)
    await db.commit()


@pytest.mark.parametrize(("result", "lost_in"), [("knocked", 1), ("champion", None)])
async def test_a_settled_result_carries_into_a_week_with_no_odds(
    db: AsyncSession,
    projected: dict[str, Any],
    client: httpx.AsyncClient,
    result: str,
    lost_in: int | None,
) -> None:
    league, team, user = projected["league"], projected["team"], projected["user"]
    await forget(db)
    await season_odds.compute_season_odds(db, league, 9)
    await settle(db, team.id, 9, result=result, out_round=lost_in)
    league.season_rules = {**league.season_rules, "playoff_week_start": 8}
    league.current_week = 10  # this week's bracket read failed: nothing saved for it
    await db.commit()

    odds = await home_odds(client, user.id)

    assert (odds["result"], odds["out_round"], odds["title"]) == (result, lost_in, None)


async def test_a_bracket_we_cannot_read_keeps_what_was_settled(
    db: AsyncSession, projected: dict[str, Any]
) -> None:
    league, team = projected["league"], projected["team"]
    teams = await in_playoffs_from_week_9(db, league)
    await forget(db)
    await season_odds.compute_season_odds(db, league, 9)
    await settle(db, team.id, 9, result="champion")
    # a week into the playoffs, where a bracket with nothing in it can't be right
    league.season_rules = {**league.season_rules, "playoff_week_start": 8}
    await db.commit()

    for bracket in (Bracket(()), Bracket((BracketGame(1, "nobody", teams[0].external_id, None),))):
        await season_odds.compute_season_odds(db, league, 9, bracket)
        [mine] = [r for r in await saved(db, league.id) if r.team_id == team.id]
        await db.refresh(mine)
        assert mine.result == "champion"


async def test_a_league_with_no_saved_schedule_is_just_not_ready(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, user = projected["league"], projected["user"]
    await forget(db)
    await db.execute(delete(LeagueSchedule).where(LeagueSchedule.league_id == league.id))
    await db.commit()

    assert await season_odds.compute_season_odds(db, league, 9) == 0
    assert await saved(db, league.id) == []
    assert await home_odds(client, user.id) is None


async def test_only_so_many_simulations_run_at_once(
    db: AsyncSession, projected: dict[str, Any], monkeypatch: pytest.MonkeyPatch, engine: Any
) -> None:
    league = projected["league"]
    running, most = 0, 0
    lock = threading.Lock()

    def slow(*_: Any, **__: Any) -> dict[int, Any]:
        nonlocal running, most
        with lock:
            running += 1
            most = max(most, running)
        time.sleep(0.15)
        with lock:
            running -= 1
        raise SimulationRefused("enough")

    monkeypatch.setattr(season_odds, "simulate_season", slow)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def one() -> None:
        async with sessions() as session:
            mine = await session.get(League, league.id)
            assert mine is not None
            await season_odds.compute_season_odds(session, mine, 9)

    await forget(db)
    await asyncio.gather(*(one() for _ in range(5)))

    assert 1 <= most <= season_odds.SIMULATIONS_AT_ONCE
