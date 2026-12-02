"""Player news from ESPN (Rotowire notes): fetched, archived, and one note picked per player for
the screens (P4 step 10f, ADR-083). Shown only: never a model input.

Which note (owner, 2026-12-01): this week's newest note, posted since his team's last game; if
there is none and he is injured, the newest note since his current injury began (a long injury is
not written about every week); else none.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, Player, PlayerNews
from app.logging import get_logger
from app.sources.espn_news import NewsNote, player_notes

log = get_logger("news")
CONCURRENCY = 6
INJURED = {"questionable", "doubtful", "out", "ir", "pup", "sus", "nfi"}  # an injury tag
LISTED = {"Out", "Doubtful", "Questionable"}  # a weekly injury-report listing


@dataclass(frozen=True)
class PickedNote:
    note: NewsNote
    this_week: bool  # posted since his team's last game (the "news this week" marker)


def pick_note(
    notes: Sequence[NewsNote],
    last_game: datetime | None,
    injury_since: datetime | None,
) -> PickedNote | None:
    """`notes` newest first. `last_game`: his team's last kickoff before this week's game (None
    early in a season: every note is this week's). `injury_since`: when his current injury began
    (None when he is not injured). This week's newest note; else, if injured, the newest one since
    the injury began; else None."""
    # 1. this week's news: the newest note since his team's last game
    fresh = next((n for n in notes if last_game is None or n.published > last_game), None)
    if fresh is not None:
        return PickedNote(fresh, this_week=True)
    # 2. a long injury: the newest note since it began
    if injury_since is not None:
        older = next((n for n in notes if n.published > injury_since), None)
        if older is not None:
            return PickedNote(older, this_week=False)
    return None  # 3. nothing to show


def injury_run_start(
    listed_weeks: Iterable[int], week: int, byes: Iterable[int] = ()
) -> int | None:
    """The first week of the unbroken run of weekly injury listings that reaches `week`. A week
    is skipped only when it is his team's bye (`byes`: weeks the team had no game); this week's
    report may not be out yet. None when he is not in a run."""
    listed, bye = set(listed_weeks), set(byes)
    w = week if week in listed else week - 1 if week - 1 in listed else None
    if w is None:
        return None
    while True:
        if w - 1 in listed:
            w -= 1
        elif w - 1 in bye and w - 2 in listed:  # his team's bye in between
            w -= 2
        else:
            return w


def is_injured(status: str | None) -> bool:
    return (status or "").strip().lower() in INJURED


# --------------------------------------------------------------------------- fetching
async def followed_players(db: AsyncSession) -> list[Player]:
    """Everyone the followed leagues project this week (rosters, waiver pools) with an ESPN id."""
    from app.services.projections import projection_pool

    leagues = (await db.scalars(select(League).where(
        League.id.in_(select(LeagueMembership.league_id))))).all()  # fmt: skip
    ids: set[int] = set()
    for league in leagues:
        ids |= await projection_pool(db, league, league.current_week or 1)
    if not ids:
        return []
    rows = await db.scalars(select(Player).where(Player.id.in_(ids), Player.espn_id.is_not(None)))
    return list(rows)


async def refresh(db: AsyncSession, client: httpx.AsyncClient, now: datetime) -> dict[str, Any]:
    """Fetch each followed player's recent notes and archive the new ones. A failed fetch keeps
    what is stored."""
    players = await followed_players(db)
    limit = asyncio.Semaphore(CONCURRENCY)

    async def one(p: Player) -> tuple[Player, list[NewsNote] | None]:
        async with limit:
            return p, await player_notes(client, str(p.espn_id))

    results = await asyncio.gather(*(one(p) for p in players))
    rows, failed = [], 0
    for p, notes in results:
        if notes is None:
            failed += 1
            continue
        p.news_checked_at = now
        rows += [{"item_id": n.item_id, "player_id": p.id, "published": n.published,
                  "headline": n.headline, "story": n.story} for n in notes]  # fmt: skip
    added = 0
    for i in range(0, len(rows), 500):
        stmt = insert(PlayerNews).values(rows[i : i + 500])
        res = await db.execute(stmt.on_conflict_do_nothing(index_elements=[PlayerNews.item_id]))
        added += res.rowcount or 0  # type: ignore[attr-defined]
    await db.commit()
    return {"players": len(players), "failed": failed, "new_notes": added}


# --------------------------------------------------------------------------- reading
PRACTICE_WORDS = {
    "Full Participation in Practice": "Full",
    "Limited Participation in Practice": "Limited",
    "Did Not Participate In Practice": "Did not practice",
}


async def last_practice(
    db: AsyncSession, players: Sequence[Player], season: int, week: int
) -> dict[int, str]:
    """Each player's last practice on the official report for `week`, or for the week before
    when this week's report is not out yet (it starts on Wednesday)."""
    from app.db.models import InjuryReport

    gsis = {p.gsis_id: p.id for p in players if p.gsis_id}
    if not gsis:
        return {}
    query = select(InjuryReport).where(
        InjuryReport.season == season,
        InjuryReport.week.in_([week - 1, week]),
        InjuryReport.gsis_id.in_(list(gsis)),
        InjuryReport.practice_status.is_not(None),
    )
    rows = (await db.scalars(query)).all()
    best: dict[int, tuple[int, str]] = {}
    for r in rows:
        word = PRACTICE_WORDS.get(r.practice_status or "")
        pid = gsis[r.gsis_id]
        if word and (pid not in best or r.week > best[pid][0]):
            best[pid] = (r.week, word)
    return {pid: word for pid, (_, word) in best.items()}


async def notes_by_player(
    db: AsyncSession, player_ids: Iterable[int], since: datetime
) -> dict[int, list[NewsNote]]:
    """Archived notes posted after `since`, newest first, per player."""
    rows = await db.scalars(
        select(PlayerNews)
        .where(PlayerNews.player_id.in_(list(player_ids)), PlayerNews.published > since)
        .order_by(PlayerNews.published.desc())
    )
    out: dict[int, list[NewsNote]] = {}
    for r in rows:
        out.setdefault(r.player_id, []).append(
            NewsNote(r.item_id, r.published, r.headline, r.story)
        )
    return out


async def week_news(
    db: AsyncSession,
    players: Sequence[Player],
    season: int,
    week: int,
    statuses: dict[int, str | None],
) -> dict[int, PickedNote]:
    """The note each player shows for `week` (ADR-083). `statuses`: effective status per player."""
    from app.db.models import InjuryReport, NflGame

    if not players:
        return {}
    games = (await db.scalars(select(NflGame).where(NflGame.season == season))).all()
    kickoffs: dict[tuple[str, int], datetime] = {}
    for g in games:
        if g.kickoff_at is not None:
            kickoffs[(g.home, g.week)] = g.kickoff_at
            kickoffs[(g.away, g.week)] = g.kickoff_at

    def last_before(team: str, before_week: int) -> datetime | None:
        times = [t for (tm, w), t in kickoffs.items() if tm == team and w < before_week]
        return max(times) if times else None

    gsis = {p.gsis_id: p.id for p in players if p.gsis_id}
    listed: dict[int, set[int]] = {}
    for r in await db.scalars(select(InjuryReport).where(
            InjuryReport.season == season, InjuryReport.gsis_id.in_(list(gsis)))):  # fmt: skip
        if r.report_status in LISTED or r.roster_status == "RES":
            listed.setdefault(gsis[r.gsis_id], set()).add(r.week)
    # From March of the season's year: an injury from training camp (an August IR) still counts.
    notes = await notes_by_player(db, [p.id for p in players], datetime(season, 3, 1, tzinfo=UTC))
    out: dict[int, PickedNote] = {}
    for p in players:
        team = p.nfl_team or ""
        since = None
        if is_injured(statuses.get(p.id)):
            played = {w for (tm, w) in kickoffs if tm == team}
            byes = {w for w in range(1, week) if w not in played}
            start = injury_run_start(listed.get(p.id, ()), week, byes)
            since = last_before(team, start) if start is not None else last_before(team, week)
        picked = pick_note(notes.get(p.id, []), last_before(team, week), since)
        if picked is not None:
            out[p.id] = picked
    return out
