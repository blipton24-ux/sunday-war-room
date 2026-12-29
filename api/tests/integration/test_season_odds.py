"""Saved playoff and title odds (P5 steps 5 and 6): sync job to Home."""

from typing import Any

import httpx
import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import Bracket, BracketGame
from app.db.models import RestOfSeasonProjection, SeasonOdds, Team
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
    assert row.week == 9 and row.reason is None and row.out is None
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
        "out": None,
        "out_round": None,
        "reason": None,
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
    out = [(rows[t.id].out, rows[t.id].out_round) for t in teams]
    assert out[:4] == [(None, None)] * 4
    assert out[4:8] == [("knocked", 1)] * 4
    assert out[8:] == [("missed", None)] * 4
    assert sum(rows[t.id].title or 0 for t in teams[:4]) == pytest.approx(1)
    assert (await home_odds(client, projected["user"].id))["in_playoffs"] is True
