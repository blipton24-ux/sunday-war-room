"""ESPN's return dates stored on injured players (P4 step 13c, ADR-089), ESPN mocked."""

from datetime import UTC, date, datetime

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Player
from app.services import return_dates
from tests.unit.test_late_injuries import espn

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=UTC)


async def test_each_injured_players_newest_return_date_is_stored(db: AsyncSession) -> None:
    hurt = Player(name="Hurt WR", position="WR", nfl_team="KC", espn_id="100",
                  injury_status="IR")  # fmt: skip
    healthy = Player(name="Healthy RB", position="RB", nfl_team="KC", espn_id="200")
    db.add_all([hurt, healthy])
    await db.commit()
    entries = {
        "100/1": {"status": "Injured Reserve", "date": "2026-12-01T12:00Z",
                  "details": {"returnDate": "2026-12-20"}},
        "100/2": {"status": "Injured Reserve", "date": "2026-12-15T12:00Z",
                  "details": {"returnDate": "2027-01-04"}},  # newer: wins
        "200/3": {"status": "Active", "date": "2026-12-15T12:00Z",
                  "details": {"returnDate": "2026-12-20"}},
    }  # fmt: skip
    calls: list[str] = []
    async with httpx.AsyncClient(transport=espn(entries, calls)) as client:
        result = await return_dates.refresh(db, client, NOW)
    await db.refresh(hurt)
    await db.refresh(healthy)
    assert result["changed"] == 1
    assert hurt.return_date == date(2027, 1, 4)
    assert healthy.return_date is None  # not listed injured: not read
    async with httpx.AsyncClient(transport=espn(entries, calls)) as client:
        assert (await return_dates.refresh(db, client, NOW))["changed"] == 0
