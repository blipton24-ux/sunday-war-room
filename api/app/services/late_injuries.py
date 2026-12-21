"""Late injuries (P4 step 10d, ADR-074): inactives and late status changes from ESPN's injury
feed, read for teams kicking off within POLL_AHEAD, so projections change before they freeze.

Owner's rule (2026-11-30): only **game-day** entries count, the ones posted in the hours before
that game's kickoff. During the week a player's status comes from the official report (Sleeper's
player list, nflverse); an ESPN note such as "remains in concussion protocol" on a Monday is
about today, not about Sunday, and must not zero him all week. On game day both answer "is he
playing today?", so the newer one, ESPN's, wins; it is stored apart (`Player.gameday_*`) so the
daily player-list sync cannot undo it.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.espn_teams import pro_team_id
from app.db.models import League, LeagueMembership, NflGame, Player
from app.logging import get_logger
from app.sources.espn_injuries import InjuryEntry, team_injuries

log = get_logger("late_injuries")
POLL_AHEAD = timedelta(hours=2)  # teams whose kickoff is this close are polled
GAMEDAY_WINDOW = timedelta(hours=12)  # an entry this long before kickoff, or less, is game day
# ESPN's game designation -> ours (Sleeper's words, as `Player.injury_status` holds them).
ESPN_STATUS = {"Out": "Out", "Doubtful": "Doubtful", "Questionable": "Questionable",
               "Injured Reserve": "IR", "Suspension": "Sus", "Active": ""}  # fmt: skip
POLLED_POSITIONS = ("QB", "RB", "WR", "TE", "K")
_seen: set[str] = set()  # entry ids already read by this process (re-reading changes nothing)


def counts_for_game(entry_at: datetime, kickoff_at: datetime) -> bool:
    """Does an ESPN entry posted at `entry_at` speak for the game kicking off at `kickoff_at`?
    Game-day only: within GAMEDAY_WINDOW before kickoff, and not after it (an in-game injury is
    about the game already frozen)."""
    return timedelta(0) <= kickoff_at - entry_at <= GAMEDAY_WINDOW


def effective_status(p: Player, season: int, week: int) -> str | None:
    """The status projections use: a game-day status for this very game, else the regular one."""
    if p.gameday_status is not None and (p.gameday_season, p.gameday_week) == (season, week):
        return p.gameday_status or None  # "" = active on game day
    return p.injury_status


async def poll(db: AsyncSession, client: httpx.AsyncClient, now: datetime) -> dict[str, Any]:
    """One pass: read new game-day entries for teams kicking off soon, store each player's newest,
    and recompute the players whose status changed. Returns counts for the job log."""
    games = (await db.scalars(select(NflGame).where(
        NflGame.kickoff_at > now, NflGame.kickoff_at <= now + POLL_AHEAD,
        NflGame.game_type == "REG"))).all()  # fmt: skip
    kickoff: dict[str, tuple[datetime, int, int]] = {}
    for g in games:
        if g.kickoff_at is not None:
            for team in (g.home, g.away):
                kickoff[team] = (g.kickoff_at, g.season, g.week)
    if not kickoff:
        return {"games": 0}
    players = (await db.scalars(select(Player).where(
        Player.nfl_team.in_(list(kickoff)), Player.espn_id.is_not(None),
        Player.position.in_(POLLED_POSITIONS)))).all()  # fmt: skip
    by_espn = {str(p.espn_id): p for p in players}
    entries: list[InjuryEntry] = []
    for team in kickoff:
        tid = pro_team_id(team)
        wanted = {str(p.espn_id) for p in players if p.nfl_team == team}
        if tid is not None and wanted:
            entries += await team_injuries(client, tid, wanted, _seen)
    newest: dict[str, InjuryEntry] = {}
    for e in entries:
        _seen.add(e.entry_id)
        p = by_espn.get(e.athlete_id)
        if p is None or not counts_for_game(e.at, kickoff[p.nfl_team or ""][0]):
            continue
        if e.athlete_id not in newest or e.at > newest[e.athlete_id].at:
            newest[e.athlete_id] = e
    changed: dict[tuple[int, int], set[int]] = {}
    for athlete, e in newest.items():
        status = ESPN_STATUS.get(e.status)
        if status is None:
            log.warning("espn_status_unknown", status=e.status, athlete=athlete)
            continue
        p = by_espn[athlete]
        _, season, week = kickoff[p.nfl_team or ""]
        if (
            p.gameday_at is not None
            and p.gameday_at >= e.at
            and (p.gameday_season, p.gameday_week) == (season, week)
        ):
            continue  # nothing newer for this game
        before = effective_status(p, season, week)
        p.gameday_status, p.gameday_season, p.gameday_week, p.gameday_at = (
            status,
            season,
            week,
            e.at,
        )
        if effective_status(p, season, week) != before:
            changed.setdefault((season, week), set()).add(p.id)
            log.info("gameday_status", player=p.name, before=before, after=status or "active",
                     note=e.comment[:120])  # fmt: skip
    await db.commit()
    recomputed = 0
    for (season, week), ids in changed.items():
        recomputed += await recompute(db, season, week, ids)
    return {"games": len(games), "teams": len(kickoff), "entries": len(entries),
            "changed": sum(len(v) for v in changed.values()), "recomputed": recomputed}  # fmt: skip


async def recompute(db: AsyncSession, season: int, week: int, player_ids: set[int]) -> int:
    """Re-project changed players in every followed league that projects them this week (both
    model versions; frozen rows never change)."""
    from app.services.lineup_calls import record_calls_safely
    from app.services.projections import compute_projections, projection_pool

    followed = select(LeagueMembership.league_id)
    leagues = (
        await db.scalars(select(League).where(League.season == season, League.id.in_(followed)))
    ).all()
    done = 0
    for league in leagues:
        ids = player_ids & await projection_pool(db, league, week)
        if ids:
            await compute_projections(db, league, week, player_ids=ids)
            await record_calls_safely(db, league, week)  # the advice may have changed (ADR-156)
            done += len(ids)
    return done
