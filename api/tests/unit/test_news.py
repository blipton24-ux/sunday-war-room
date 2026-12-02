"""Player news (P4 step 10f, ADR-083): the ESPN feed reader, the injury run, and which note shows.
Shapes copied from ESPN's real feed (2026-12-01)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.services.news import injury_run_start, is_injured, pick_note
from app.sources import espn_news
from app.sources.espn_news import NewsNote

LAST_GAME = datetime(2026, 11, 30, 1, 20, tzinfo=UTC)  # his team's week-12 kickoff


def note(day: datetime, text: str = "note") -> NewsNote:
    return NewsNote(f"id-{day.isoformat()}", day, text, text)


def test_this_weeks_note_wins_and_an_old_one_shows_only_for_an_injury() -> None:
    fresh = note(LAST_GAME + timedelta(days=1), "Allgeier took advantage, season high in touches")
    stale = note(LAST_GAME - timedelta(days=60), "placed on injured reserve")
    # this week's note, for anyone
    picked = pick_note([fresh, stale], LAST_GAME, None)
    assert picked is not None and picked.note is fresh and picked.this_week
    # a healthy player with nothing this week: no line
    assert pick_note([stale], LAST_GAME, None) is None
    # injured since before the old note: the old note, marked as not this week
    since = LAST_GAME - timedelta(days=70)
    picked = pick_note([stale], LAST_GAME, since)
    assert picked is not None and picked.note is stale and not picked.this_week
    # a note from before his current injury began: not about it
    assert pick_note([stale], LAST_GAME, LAST_GAME - timedelta(days=30)) is None
    # early in a season (no last game): every note is this week's
    assert pick_note([stale], None, None) is not None
    assert pick_note([], LAST_GAME, since) is None


def test_the_injury_run_skips_only_his_teams_bye_and_needs_to_reach_this_week() -> None:
    # real 2026 patterns (weekly listings); a missing week is skipped only on the team's bye
    assert injury_run_start([4, 5, 7, 8, 9, 10, 11, 12], 13, byes={6}) == 4  # Achane
    assert injury_run_start([3, 4, 5, 6, 7, 9, 10, 11, 12], 13, byes={8}) == 3  # Dart
    # Henderson: week 7 missing but the Patriots played: healthy then, the run starts at 8
    assert injury_run_start([1, 6, 8, 9, 10, 12], 13, byes={11}) == 8
    assert injury_run_start([2, 4, 5, 10, 11], 13, byes={9}) is None  # McConkey: healthy wk 12
    assert injury_run_start([12], 13) == 12  # this week's report not out yet
    assert injury_run_start([], 13) is None


def test_what_counts_as_injured() -> None:
    assert is_injured("Questionable") and is_injured("IR") and is_injured(" out ")
    assert not is_injured(None) and not is_injured("") and not is_injured("Active")


def feed(items: list[dict[str, Any]], calls: list[str]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, json={"resultsCount": len(items), "feed": items})

    return httpx.MockTransport(handle)


async def test_only_rotowire_notes_are_read_newest_first() -> None:
    items = [
        {"id": "1", "type": "Media", "headline": "Why Field Yates likes him",
         "published": "2026-11-30T17:19:00Z", "story": "..."},
        {"id": 2, "type": "Rotowire", "headline": "Older note", "published": "2026-11-23T10:00:00Z",
         "story": "older"},
        {"id": "3", "type": "Rotowire", "headline": "McConkey caught two of six targets",
         "published": "2026-11-30T02:09:10Z", "story": "McConkey suited up..."},
        {"id": "4", "type": "Rotowire", "headline": "", "published": "2026-11-30T03:00:00Z"},
        {"id": "5", "type": "Rotowire", "headline": "bad date", "published": "yesterday"},
    ]  # fmt: skip
    calls: list[str] = []
    async with httpx.AsyncClient(transport=feed(items, calls)) as client:
        notes = await espn_news.player_notes(client, "4612826")
    assert notes is not None and [n.item_id for n in notes] == ["3", "2"]
    assert notes[0].published == datetime(2026, 11, 30, 2, 9, 10, tzinfo=UTC)
    assert "playerId=4612826" in calls[0]


async def test_a_failing_feed_is_none_so_nothing_stored_is_lost() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(502))
    async with httpx.AsyncClient(transport=transport) as client:
        assert await espn_news.player_notes(client, "1") is None
