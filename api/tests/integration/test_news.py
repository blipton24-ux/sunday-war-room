"""Player news against the database (P4 step 10f, ADR-083): the archive and the note on screen."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import InjuryReport, NflGame, Player, PlayerNews
from app.services import news


async def test_notes_are_archived_once_and_a_failure_keeps_them(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    p = Player(name="Tyler Allgeier", position="RB", nfl_team="ARI", espn_id="4373626")
    db.add(p)
    await db.commit()

    async def followed(db: Any) -> list[Player]:
        return [p]

    monkeypatch.setattr(news, "followed_players", followed)
    item = {"id": "65", "type": "Rotowire", "headline": "Allgeier took advantage",
            "published": "2026-11-30T20:00:00Z", "story": "season high in touches"}  # fmt: skip
    ok = httpx.MockTransport(lambda r: httpx.Response(200, json={"feed": [item]}))
    now = datetime(2026, 12, 1, 12, tzinfo=UTC)
    async with httpx.AsyncClient(transport=ok) as client:
        first = await news.refresh(db, client, now)
        again = await news.refresh(db, client, now + timedelta(hours=3))
    assert (first["new_notes"], again["new_notes"]) == (1, 0)  # archived once
    down = httpx.MockTransport(lambda r: httpx.Response(503))
    async with httpx.AsyncClient(transport=down) as client:
        failed = await news.refresh(db, client, now + timedelta(hours=6))
    assert failed["failed"] == 1
    assert await db.scalar(select(func.count()).select_from(PlayerNews)) == 1  # kept
    await db.refresh(p)
    assert p.news_checked_at == now + timedelta(hours=3)  # the failed run did not count


async def test_a_long_injury_shows_the_note_from_when_it_began(db: AsyncSession) -> None:
    """Dart: on a reserve list from week 3; his note is from September, still the one to show."""
    for w in range(1, 14):
        db.add(NflGame(game_id=f"nyg{w}", season=2026, week=w, game_type="REG", home="NYG",
                       away=f"T{w:02d}", kickoff_at=datetime(2026, 9, 6, 17, tzinfo=UTC)
                       + timedelta(weeks=w - 1)))  # fmt: skip
    dart = Player(name="Jaxson Dart", position="QB", nfl_team="NYG", gsis_id="00-dart",
                  injury_status="IR")  # fmt: skip
    healthy = Player(name="Other QB", position="QB", nfl_team="NYG", gsis_id="00-other")
    db.add_all([dart, healthy])
    await db.flush()
    db.add_all([InjuryReport(gsis_id="00-dart", season=2026, week=w, roster_status="RES")
                for w in range(3, 13)])  # fmt: skip
    old = datetime(2026, 9, 30, tzinfo=UTC)
    db.add_all([PlayerNews(item_id="d1", player_id=dart.id, published=old,
                           headline="Dart remains done for the 2026 regular season", story="..."),
                PlayerNews(item_id="o1", player_id=healthy.id, published=old,
                           headline="Old note, healthy player", story="...")])  # fmt: skip
    await db.commit()
    picked = await news.week_news(db, [dart, healthy], 2026, 13,
                                  {dart.id: "IR", healthy.id: None})  # fmt: skip
    assert picked[dart.id].note.headline.startswith("Dart remains done")
    assert not picked[dart.id].this_week
    assert healthy.id not in picked  # nothing this week, not injured: no line
