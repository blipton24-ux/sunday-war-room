"""The odds step never takes the sync down with it, even when the database is in a bad way."""

from typing import Any, cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League
from app.jobs import league_jobs
from app.services import season_odds


class BrokenSession:
    async def rollback(self) -> None:
        raise RuntimeError("connection is gone")

    async def refresh(self, _: object) -> None:
        raise RuntimeError("connection is gone")


def broken_session() -> AsyncSession:
    return cast(AsyncSession, BrokenSession())


def league() -> League:
    return League(id=1, external_id="1", season_rules={"playoff_week_start": 15})


async def broken(*_: Any, **__: Any) -> Any:
    raise RuntimeError("no odds today")


async def test_a_failed_rollback_stays_inside_the_odds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(season_odds, "compute_season_odds", broken)
    await season_odds.season_odds_safely(broken_session(), league(), 9)


async def test_a_failed_rollback_stays_inside_the_bracket_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(league_jobs, "read_league", broken)
    await league_jobs.playoff_odds_step({}, broken_session(), league(), 16)
