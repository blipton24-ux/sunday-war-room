"""Late injuries end to end against the database (P4 step 10d, ADR-074), ESPN mocked."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import NflGame, Player
from app.services import late_injuries
from tests.unit.test_late_injuries import espn

NOW = datetime(2026, 12, 6, 16, 30, tzinfo=UTC)  # 11:30 Eastern, Sunday of week 13
KICKOFF = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)


async def test_an_inactive_posted_before_kickoff_reaches_the_player_and_is_recomputed(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    db.add(NflGame(game_id="g13", season=2026, week=13, game_type="REG", home="LAC",
                   away="NE", kickoff_at=KICKOFF))  # fmt: skip
    herbert = Player(name="Justin Herbert", position="QB", nfl_team="LAC", espn_id="100",
                     injury_status="Questionable")  # fmt: skip
    other = Player(name="Other RB", position="RB", nfl_team="LAC", espn_id="200")
    db.add_all([herbert, other])
    await db.commit()
    late_injuries._seen.clear()
    entries = {
        # Monday's note: not game day, ignored
        "200/1": {"status": "Out", "date": (KICKOFF - timedelta(days=6)).isoformat()},
        # 80 minutes before kickoff: inactive
        "100/2": {"status": "Out", "date": (KICKOFF - timedelta(minutes=80)).isoformat(),
                  "shortComment": "Herbert (concussion) is inactive for the game."},
    }  # fmt: skip
    recomputed: list[Any] = []

    async def record(db: Any, season: int, week: int, ids: set[int]) -> int:
        recomputed.append((season, week, ids))
        return len(ids)

    monkeypatch.setattr(late_injuries, "recompute", record)
    calls: list[str] = []
    async with httpx.AsyncClient(transport=espn(entries, calls)) as client:
        result = await late_injuries.poll(db, client, NOW)

    await db.refresh(herbert)
    await db.refresh(other)
    assert result["changed"] == 1 and recomputed == [(2026, 13, {herbert.id})]
    assert late_injuries.effective_status(herbert, 2026, 13) == "Out"
    assert herbert.injury_status == "Questionable"  # the regular status is left alone
    assert other.gameday_status is None  # Monday's note never counted

    # the next poll finds nothing new and recomputes nothing
    recomputed.clear()
    async with httpx.AsyncClient(transport=espn(entries, calls)) as client:
        again = await late_injuries.poll(db, client, NOW + timedelta(minutes=15))
    assert again["changed"] == 0 and recomputed == []


async def test_nothing_happens_when_no_game_is_close(db: AsyncSession) -> None:
    db.add(NflGame(game_id="g13", season=2026, week=13, game_type="REG", home="LAC",
                   away="NE", kickoff_at=KICKOFF))  # fmt: skip
    await db.commit()
    transport = httpx.MockTransport(lambda r: httpx.Response(500))
    async with httpx.AsyncClient(transport=transport) as client:
        assert await late_injuries.poll(db, client, KICKOFF - timedelta(hours=5)) == {"games": 0}
