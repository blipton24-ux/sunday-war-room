"""Late injuries (P4 step 10d, ADR-074): ESPN's injury feed, the game-day rule and the Sunday
player-list fetch. ESPN's shapes are copied from real responses (2026-11-30, Chargers)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.db.models import Player
from app.jobs.league_jobs import players_fetch_due
from app.services.late_injuries import counts_for_game, effective_status
from app.sources import espn_injuries

KICKOFF = datetime(2026, 11, 29, 21, 5, tzinfo=UTC)  # Chargers vs Patriots, week 12


def test_only_game_day_entries_speak_for_the_game() -> None:
    # "Mesidor (ankle) is inactive for Sunday's game": 71 minutes before kickoff
    assert counts_for_game(KICKOFF - timedelta(minutes=71), KICKOFF)
    assert counts_for_game(KICKOFF - timedelta(hours=11), KICKOFF)  # that morning
    # Monday's "remains in concussion protocol, Out": about today, not Sunday
    assert not counts_for_game(KICKOFF - timedelta(days=6), KICKOFF)
    assert not counts_for_game(KICKOFF - timedelta(hours=13), KICKOFF)  # the night before
    # "ruled out for the remainder of the game": after kickoff, the game is frozen
    assert not counts_for_game(KICKOFF + timedelta(hours=2), KICKOFF)


def test_a_game_day_status_holds_for_that_game_only() -> None:
    p = Player(name="x", injury_status="Questionable", gameday_status="Out",
               gameday_season=2026, gameday_week=12)  # fmt: skip
    assert effective_status(p, 2026, 12) == "Out"
    assert effective_status(p, 2026, 13) == "Questionable"  # next week: the report again
    p.gameday_status = ""  # active on game day
    assert effective_status(p, 2026, 12) is None


@pytest.mark.parametrize(
    ("utc", "due"),
    [
        (datetime(2026, 12, 2, 9, 15, tzinfo=UTC), True),  # Wednesday morning
        (datetime(2026, 12, 2, 9, 45, tzinfo=UTC), False),  # the same day's second tick
        (datetime(2026, 12, 6, 9, 15, tzinfo=UTC), False),  # Sunday morning: waits
        (datetime(2026, 12, 6, 16, 45, tzinfo=UTC), True),  # Sunday 11:45 EST
        (datetime(2026, 12, 6, 15, 45, tzinfo=UTC), False),  # 10:45 EST: too early
        (datetime(2026, 10, 4, 15, 45, tzinfo=UTC), True),  # Sunday 11:45 EDT (October)
    ],
)
def test_the_player_list_waits_for_sunday_inactives(utc: datetime, due: bool) -> None:
    assert players_fetch_due(utc) is due


def espn(entries: dict[str, dict[str, Any]], calls: list[str]) -> httpx.MockTransport:
    """ESPN's injury list (links only) and one entry per link, as the real feed answers."""
    prefix = "http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/2026"

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if request.url.path.endswith("/injuries") and "/teams/" in request.url.path:
            items = [
                {"$ref": f"{prefix}/athletes/{k.split('/')[0]}/injuries/{k.split('/')[1]}"}
                for k in entries
            ]
            return httpx.Response(200, json={"count": len(items), "items": items})
        athlete, entry = request.url.path.split("/athletes/")[1].split("/injuries/")
        return httpx.Response(200, json=entries[f"{athlete}/{entry}"])

    return httpx.MockTransport(handle)


async def test_only_wanted_and_unseen_entries_are_opened() -> None:
    entries = {
        "100/1": {"status": "Out", "date": "2026-11-29T19:54Z",
                  "shortComment": "Mesidor (ankle) is inactive for the game."},
        "200/2": {"status": "Questionable", "date": "2026-11-29T19:00Z"},
        "300/3": {"status": "Active", "date": "2026-11-20T10:00Z"},
        "100/4": {"weird": True},
    }  # fmt: skip
    calls: list[str] = []
    async with httpx.AsyncClient(transport=espn(entries, calls)) as client:
        found = await espn_injuries.team_injuries(client, 24, wanted={"100", "300"}, seen={"3"})
    assert [(e.athlete_id, e.status) for e in found] == [("100", "Out")]  # the odd shape dropped
    assert found[0].at == datetime(2026, 11, 29, 19, 54, tzinfo=UTC)
    assert found[0].comment.startswith("Mesidor")
    assert not any("/athletes/200/" in c or "/injuries/3" in c for c in calls)  # never opened


async def test_a_failing_feed_gives_nothing_not_an_error() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(503))
    async with httpx.AsyncClient(transport=transport) as client:
        assert await espn_injuries.team_injuries(client, 24, {"100"}, set()) == []
