"""ESPN's expected return dates for injured players (P4 step 13c, ADR-089).

Once a day, every team's injury list is read for the players we track who carry an injury status
(Questionable to injured reserve), and each one's newest entry's `returnDate` is stored on the
player. Rest-of-season value uses it only to make an absence **longer** than the status alone
says (owner, 2026-12-16): ESPN often fills in "the next game" as a placeholder, even for injured
reserve, so an earlier date is never trusted.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.espn_teams import pro_team_id
from app.db.models import Player
from app.logging import get_logger
from app.sources.espn_injuries import InjuryEntry, team_injuries

log = get_logger("return_dates")
POSITIONS = ("QB", "RB", "WR", "TE", "K")


async def refresh(db: AsyncSession, client: httpx.AsyncClient, now: datetime) -> dict[str, Any]:
    """Read every injured tracked player's newest ESPN entry and store its return date."""
    players = (await db.scalars(select(Player).where(
        Player.espn_id.is_not(None), Player.nfl_team.is_not(None),
        Player.injury_status.is_not(None), Player.injury_status != "",
        Player.position.in_(POSITIONS)))).all()  # fmt: skip
    by_espn = {str(p.espn_id): p for p in players}
    teams = sorted({p.nfl_team or "" for p in players})
    entries: list[InjuryEntry] = []
    for team in teams:
        tid = pro_team_id(team)
        wanted = {str(p.espn_id) for p in players if p.nfl_team == team}
        if tid is not None and wanted:
            entries += await team_injuries(client, tid, wanted, set())
    newest: dict[str, InjuryEntry] = {}
    for e in entries:
        if e.athlete_id not in newest or e.at > newest[e.athlete_id].at:
            newest[e.athlete_id] = e
    changed = 0
    for athlete, e in newest.items():
        p = by_espn[athlete]
        if (p.return_date, p.return_date_at) != (e.return_date, e.at):
            p.return_date, p.return_date_at = e.return_date, e.at
            changed += 1
    await db.commit()
    return {"injured": len(players), "teams": len(teams), "entries": len(newest),
            "changed": changed}  # fmt: skip


def weeks_missed(
    return_date: date | None,
    team: str | None,
    weeks: tuple[int, ...],
    kickoffs: dict[tuple[int, str], datetime],
) -> int:
    """How many of `weeks` (from the first) fall before `return_date`: a week counts when his
    team's game that week, or the week's first game when it has none, kicks off earlier."""
    if return_date is None or not weeks:
        return 0
    starts: dict[int, datetime] = {}
    for (week, _), at in kickoffs.items():
        if week not in starts or at < starts[week]:
            starts[week] = at
    missed = 0
    for week in weeks:
        kick = kickoffs.get((week, team or "")) or starts.get(week)
        if kick is None or kick.date() >= return_date:
            break
        missed += 1
    return missed
