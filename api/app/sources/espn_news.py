"""ESPN's per-player news feed (P4 step 10f, ADR-069, ADR-083). Undocumented, like the scoreboard:
shapes are checked and anything unexpected is skipped, never guessed.

`site.api.espn.com/apis/fantasy/v2/games/ffl/news/players?playerId=<espn id>` lists recent items
of several types; only **Rotowire** items are short player notes ("Media" and "Story" are
articles). Each has an `id`, `published` (UTC), `headline` (the note's first line) and `story`.
Notes are shown and archived, never a model input (no past notes to grade one on yet).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import httpx

from app.config import get_settings
from app.logging import get_logger

log = get_logger("espn_news")
NOTE_TYPE = "Rotowire"
LIMIT = 10  # the newest items asked for each time


@dataclass(frozen=True)
class NewsNote:
    item_id: str
    published: datetime
    headline: str
    story: str


def parse_item(raw: object) -> NewsNote | None:
    """One feed item as a note, or None: not a Rotowire note, or an unexpected shape."""
    if not isinstance(raw, dict) or raw.get("type") != NOTE_TYPE:
        return None
    item_id, published, headline = raw.get("id"), raw.get("published"), raw.get("headline")
    if not isinstance(item_id, str | int) or not isinstance(published, str):
        return None
    if not isinstance(headline, str) or not headline.strip():
        return None
    try:
        at = datetime.fromisoformat(published.replace("Z", "+00:00"))
    except ValueError:
        return None
    story = raw.get("story")
    return NewsNote(
        str(item_id), at, headline.strip(), story.strip() if isinstance(story, str) else ""
    )


async def player_notes(client: httpx.AsyncClient, espn_id: str) -> list[NewsNote] | None:
    """The player's recent Rotowire notes, newest first; None when the feed failed (so the caller
    keeps what it has), [] when he simply has none."""
    try:
        r = await client.get(get_settings().espn_news_url,
                             params={"playerId": espn_id, "limit": LIMIT})  # fmt: skip
        r.raise_for_status()
        feed = r.json().get("feed", [])
    except (httpx.HTTPError, ValueError, AttributeError) as e:
        log.warning("espn_news_failed", espn_id=espn_id, error=str(e))
        return None
    if not isinstance(feed, list):
        return None
    notes = [n for n in (parse_item(i) for i in feed) if n is not None]
    return sorted(notes, key=lambda n: n.published, reverse=True)
