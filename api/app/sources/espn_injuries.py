"""ESPN's per-team injury feed (P4 step 10d, ADR-074). Undocumented, like the scoreboard: shapes
are checked and anything unexpected is skipped, never guessed.

A team's list links each player's latest injury entry; the link itself carries the athlete id and
the entry id (`.../athletes/4612826/injuries/650783`), so only entries for players we track, and
only ones not seen before, are opened. Each entry has `status` (the game designation: "Out" for an
inactive, "Questionable", "Doubtful", "Injured Reserve", "Active"), `date` and a short comment.
`details.fantasyStatus` lags the inactives list (seen 2026-11-29) and is not read;
`details.returnDate` (expected return) is, for rest-of-season value (P4 step 13c).
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import date, datetime

import httpx

from app.config import get_settings
from app.logging import get_logger

log = get_logger("espn_injuries")
REF = re.compile(r"/athletes/(\d+)/injuries/(\d+)")
CONCURRENCY = 8


@dataclass(frozen=True)
class InjuryEntry:
    athlete_id: str  # ESPN's player id (Player.espn_id)
    entry_id: str
    status: str
    at: datetime
    comment: str
    return_date: date | None = None  # details.returnDate: often just the next game (13c)


def parse_entry(athlete_id: str, entry_id: str, raw: dict[str, object]) -> InjuryEntry | None:
    status, posted = raw.get("status"), raw.get("date")
    if not isinstance(status, str) or not isinstance(posted, str):
        return None
    try:
        at = datetime.fromisoformat(posted.replace("Z", "+00:00"))
    except ValueError:
        return None
    comment = raw.get("shortComment")
    details = raw.get("details")
    back = details.get("returnDate") if isinstance(details, dict) else None
    try:
        returns = date.fromisoformat(back) if isinstance(back, str) else None
    except ValueError:
        returns = None
    return InjuryEntry(
        athlete_id, entry_id, status, at, comment if isinstance(comment, str) else "", returns
    )


async def team_injuries(
    client: httpx.AsyncClient,
    pro_team_id: int,
    wanted: set[str],
    seen: set[str],
) -> list[InjuryEntry]:
    """New injury entries for one team, for athletes in `wanted` (ESPN ids); entry ids in `seen`
    are skipped. Network or shape problems give an empty list and a log line."""
    base = get_settings().espn_core_url
    try:
        r = await client.get(f"{base}/teams/{pro_team_id}/injuries", params={"limit": 200})
        r.raise_for_status()
        items = r.json().get("items", [])
    except (httpx.HTTPError, ValueError, AttributeError) as e:
        log.warning("espn_injuries_list_failed", team=pro_team_id, error=str(e))
        return []
    todo = []
    for item in items:
        ref = item.get("$ref", "") if isinstance(item, dict) else ""
        m = REF.search(ref)
        if m and m.group(1) in wanted and m.group(2) not in seen:
            todo.append((m.group(1), m.group(2), ref.replace("http://", "https://", 1)))
    limit = asyncio.Semaphore(CONCURRENCY)

    async def one(athlete: str, entry: str, url: str) -> InjuryEntry | None:
        async with limit:
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                return parse_entry(athlete, entry, resp.json())
            except (httpx.HTTPError, ValueError) as e:
                log.warning("espn_injury_entry_failed", url=url, error=str(e))
                return None

    found = await asyncio.gather(*(one(*t) for t in todo))
    return [e for e in found if e is not None]
