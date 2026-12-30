"""ARQ job functions for leagues. Thin: tracking + calling services.

ARQ passes `ctx` (a dict) first. The worker's startup fills it with:
  ctx["sessionmaker"]: async_sessionmaker   ctx["adapters"]: {"sleeper": SleeperAdapter}
Adapters are looked up through app.adapters.registry, never by reaching into ctx directly.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import (
    AuthRequired,
    Bracket,
    CredentialsInvalid,
    LeagueAdapter,
    NflState,
    UnsupportedLeague,
)
from app.adapters.espn import EspnAccess
from app.adapters.registry import adapter_for, espn_for, nfl_source, sleeper_discovery
from app.db.models import League, LeagueMembership, PlatformAccount, SyncRun
from app.jobs.tracking import ACTIVE, create_run, expire_stale_runs, run_tracked
from app.logging import get_logger
from app.model.rest_of_season import last_fantasy_week
from app.services import late_injuries, news, past_weeks, return_dates
from app.services.credentials import (
    NEEDS_RECONNECT,
    OK,
    decrypt_espn,
    espn_candidates,
    set_status,
)
from app.services.lineup_log import log_lineups_safely
from app.services.live import live_update
from app.services.projections import (
    compute_projections,
    compute_rest_of_season,
    projection_pool,
)
from app.services.season_odds import (
    champion_known,
    league_rules,
    record_results,
    recover,
    season_odds_safely,
)
from app.services.sync import (
    players_are_stale,
    sync_league,
    upsert_platform_players,
    week_scores,
)
from app.sources.espn_scoreboard import fetch_week

log = get_logger("league_jobs")

Ctx = dict[str, Any]


async def read_league[T](
    ctx: Ctx, db: AsyncSession, league: League, work: Callable[[LeagueAdapter], Awaitable[T]]
) -> T:
    """Run `work` with an adapter that can read this league.

    Sleeper needs no login. A private ESPN league is read with a follower's cookies (best first);
    cookies the platform refuses are marked for reconnect and the next follower's are tried
    (ADR-051). When none work, CredentialsInvalid says everyone must reconnect.
    """
    if league.platform != "espn":
        return await work(adapter_for(ctx, league.platform))  # type: ignore[arg-type]
    failure: CredentialsInvalid | None = None
    # Plain ids, read up front: a rollback expires every loaded object, and an expired object
    # can't be read again in async code. Accounts are reloaded fresh when they need updating.
    attempts = [
        (c.account.id if c.account else None, c.access) for c in await espn_candidates(db, league)
    ]
    for account_id, access in attempts:
        try:
            result = await work(adapter_for(ctx, "espn", access))
        except CredentialsInvalid as exc:
            await db.rollback()
            await _mark(db, account_id, NEEDS_RECONNECT)
            failure = exc
            continue
        await _mark(db, account_id, OK, only_if_not=OK)
        return result
    raise failure or CredentialsInvalid("Every follower of this ESPN league needs to reconnect")


async def _mark(
    db: AsyncSession, account_id: int | None, status: str, *, only_if_not: str | None = None
) -> None:
    """Set a platform account's status (reloading it, so it is safe after a rollback)."""
    if account_id is None:
        return
    account = await db.get(PlatformAccount, account_id)
    if account is not None and account.status != only_if_not:
        await set_status(db, account, status)


# The bracket is extra: a platform that is slow with it shouldn't hold a sync open.
BRACKET_SECONDS = 15.0


async def _bracket(ctx: Ctx, db: AsyncSession, league: League, external_id: str) -> Bracket:
    return await read_league(
        ctx,
        db,
        league,
        lambda adapter: asyncio.wait_for(adapter.fetch_bracket(external_id), BRACKET_SECONDS),
    )


async def final_results_step(
    ctx: Ctx, db: AsyncSession, league: League, *, postseason: bool
) -> None:
    """After the NFL regular season a final played in its last week is still unread: read the
    bracket for results only. Once; then once a day through the NFL postseason while the
    champion is unknown. Never fails a sync."""
    rules = league_rules(league)
    start, asked = rules.playoff_week_start, league.results_read_at
    now = datetime.now(UTC)
    if start is None or (asked and (not postseason or now - asked < timedelta(days=1))):
        return
    if await champion_known(db, league.id):
        return
    league_id, external_id = league.id, league.external_id
    try:
        league.results_read_at = now  # before asking: a failure waits its turn too
        await db.commit()
        bracket = await _bracket(ctx, db, league, external_id)
        await db.refresh(league)  # a refused ESPN login rolls back and expires it
        last = last_fantasy_week(start, rules.playoff_teams, rules.playoff_round)
        scores = await read_league(
            ctx,
            db,
            league,
            lambda adapter: week_scores(adapter, external_id, range(start, last + 1)),
        )
        await db.refresh(league)
        await record_results(db, league, bracket, scores)
    except Exception as exc:
        log.warning("final_results_failed", league_id=league_id, error=str(exc))
        await recover(db, league)


async def playoff_odds_step(ctx: Ctx, db: AsyncSession, league: League, week: int) -> None:
    """This week's odds, with the real bracket once the playoffs start. Never fails a sync; a
    bracket that can't be read leaves the saved odds as they were."""
    bracket = None
    start = (league.season_rules or {}).get("playoff_week_start")
    if start and week >= start:
        league_id, external_id = league.id, league.external_id
        try:
            bracket = await _bracket(ctx, db, league, external_id)
            await db.refresh(league)  # a refused ESPN login rolls back and expires it
        except Exception as exc:
            log.warning("bracket_read_failed", league_id=league_id, error=str(exc))
            await recover(db, league)
            return
    await season_odds_safely(db, league, week, bracket)


def season_week(state: NflState) -> tuple[int, int]:
    """The week to treat as 'current'. Off-season/preseason clamps to week 1."""
    week = state.week if state.season_type == "regular" else 1
    return state.season, max(1, week)


async def connect_sleeper(ctx: Ctx, run_id: int, user_id: int, username: str) -> dict[str, Any]:
    """Find a Sleeper user's leagues for the current season and link the account."""
    source = nfl_source(ctx)
    finder = sleeper_discovery(ctx)

    async def body(db: AsyncSession) -> dict[str, Any]:
        state = await source.fetch_state()
        season, _ = season_week(state)
        su = await finder.find_user(username)
        leagues = await finder.find_leagues(su, season)
        stmt = insert(PlatformAccount).values(
            user_id=user_id,
            platform="sleeper",
            external_user_id=su.external_user_id,
            display_name=su.username,
        )
        await db.execute(
            stmt.on_conflict_do_update(
                index_elements=[PlatformAccount.user_id, PlatformAccount.platform],
                set_={
                    "external_user_id": stmt.excluded.external_user_id,
                    "display_name": stmt.excluded.display_name,
                },
            )
        )
        await db.commit()
        return {
            "username": su.username,
            "sleeper_user_id": su.external_user_id,
            "season": season,
            "leagues": [
                {
                    "external_id": lg.external_id,
                    "name": lg.name,
                    "season": lg.season,
                    "total_teams": lg.total_teams,
                }
                for lg in leagues
            ],
        }

    result = await run_tracked(ctx["sessionmaker"], run_id, body, job_try=ctx.get("job_try", 1))
    assert result is not None
    return result


async def connect_espn(ctx: Ctx, run_id: int, user_id: int, account_id: int) -> dict[str, Any]:
    """List the ESPN football leagues a user's saved cookies belong to this season (ADR-051).

    Only the account id travels through the queue: the cookies are read (and decrypted) here, from
    the database, because job arguments are stored unencrypted in Redis.
    """
    source = nfl_source(ctx)

    async def body(db: AsyncSession) -> dict[str, Any]:
        account = await db.get(PlatformAccount, account_id)
        if account is None or account.user_id != user_id or account.platform != "espn":
            raise LookupError(f"ESPN account {account_id} not found")
        if account.credentials_encrypted is None:  # disconnected while this job waited
            raise LookupError(f"ESPN account {account_id} is disconnected")
        season, _ = season_week(await source.fetch_state())
        adapter = espn_for(ctx, EspnAccess(season, decrypt_espn(account)))
        try:
            found = await adapter.find_leagues()
        except CredentialsInvalid:
            await set_status(db, account, NEEDS_RECONNECT)
            raise
        await set_status(db, account, OK)
        return {
            "via": "cookies",
            "account_id": account.id,
            "season": season,
            "leagues": [
                {
                    "external_id": ref.external_id,
                    "name": ref.name,
                    "season": ref.season,
                    "total_teams": ref.total_teams,
                    "team_id": team_id,  # ESPN says which team is the user's: preselect it
                }
                for ref, team_id in found
            ],
        }

    result = await run_tracked(ctx["sessionmaker"], run_id, body, job_try=ctx.get("job_try", 1))
    assert result is not None
    return result


async def probe_espn(
    ctx: Ctx, run_id: int, user_id: int, league_id: str, season: int | None
) -> dict[str, Any]:
    """Ask ESPN once, with no cookies, whether a pasted league is public (ADR-051).

    Public: the league and its teams are returned so the user can pick theirs. Private: the
    result says so and the screen asks for the cookies. A league type we can't score is reported
    in plain words. An unknown league fails the run.
    """
    source = nfl_source(ctx)

    async def body(db: AsyncSession) -> dict[str, Any]:
        current, _ = season_week(await source.fetch_state())
        use_season = season or current
        adapter = espn_for(ctx, EspnAccess(use_season, None))
        try:
            _, name, teams = await adapter.probe(league_id)
        except AuthRequired:
            return {"private": True, "external_id": league_id, "season": use_season}
        except UnsupportedLeague as exc:
            return {"unsupported": str(exc), "external_id": league_id, "season": use_season}
        return {
            "public": True,
            "via": "link",
            "season": use_season,
            "leagues": [
                {
                    "external_id": league_id,
                    "name": name,
                    "season": use_season,
                    "total_teams": len(teams),
                    "team_id": None,
                }
            ],
            "teams": [{"external_id": tid, "name": tname} for tid, tname in teams],
        }

    result = await run_tracked(ctx["sessionmaker"], run_id, body, job_try=ctx.get("job_try", 1))
    assert result is not None
    return result


async def sync_league_job(ctx: Ctx, run_id: int, league_id: int) -> dict[str, Any]:
    """Refresh one league. First sync also back-fills every past week of the season."""
    source = nfl_source(ctx)

    async def body(db: AsyncSession) -> dict[str, Any]:
        league = await db.get(League, league_id)
        if league is None:
            raise LookupError(f"league {league_id} not found")
        state = await source.fetch_state()
        season, week = season_week(state)
        if season != league.season:
            # A past season's league: its final week is the last one with games.
            week = 17
        if await players_are_stale(db):
            # Sleeper's list is the master list for every platform (ADR-053).
            await upsert_platform_players(db, "sleeper", await source.fetch_players())
        # Every past week not yet synced after it ended, plus last week again (late stat
        # corrections). The worker runs on game days only, so a week can end with no sync, or
        # with one from mid-Sunday; a first sync fetches the whole season (ADR-145).
        done = league.final_through_week or 0
        history = sorted(set(range(done + 1, week)) | {w for w in (week - 1,) if w})
        external_id = league.external_id  # read now: a failed attempt's rollback expires `league`
        # Past the NFL regular season there is no week to work odds out for (`week` is only a
        # stand-in), and Home keeps what the season settled.
        off_season = state.season_type != "regular" or season != league.season
        over = season > league.season or (
            season == league.season and state.season_type in ("post", "off")
        )
        synced = await read_league(
            ctx,
            db,
            league,
            lambda adapter: sync_league(
                db,
                adapter,
                external_id,
                current_week=week,
                history_weeks=history,
                off_season=off_season,
            ),
        )
        pool = await projection_pool(db, synced, week)
        projected = await compute_projections(db, synced, week, player_ids=pool)
        ros = await compute_rest_of_season(db, synced, week, pool)
        await log_lineups_safely(db, synced, week)  # the advice just changed (ADR-156)
        fill = bool(await past_weeks.weeks_to_fill(db, synced))
        synced_id = synced.id
        # last: nothing else depends on the odds
        if not off_season:
            await playoff_odds_step(ctx, db, synced, week)
        elif over:
            postseason = state.season_type == "post"
            await final_results_step(ctx, db, synced, postseason=postseason)
        return {"league_id": synced_id, "week": week, **projected, "rest_of_season": ros,
                "fill_in": fill}  # fmt: skip

    result = await run_tracked(ctx["sessionmaker"], run_id, body, job_try=ctx.get("job_try", 1))
    assert result is not None
    if result["fill_in"] and "redis" in ctx:
        # Weeks the app missed (a league that just connected): its own job, so the screens don't
        # wait for it. The fixed job id keeps it to one at a time per league.
        await ctx["redis"].enqueue_job(
            "fill_in_past_weeks_job", league_id, _job_id=f"past-weeks-{league_id}"
        )
    return result


async def fill_in_past_weeks_job(ctx: Ctx, league_id: int) -> dict[str, Any]:
    """Project and grade the weeks this league's scoring is missing (ADR-159)."""
    async with ctx["sessionmaker"]() as db:
        league = await db.get(League, league_id)
        if league is None:  # disconnected since
            return {"weeks": [], "rows": 0}
        return await past_weeks.fill_in(db, league)


async def sync_players_job(ctx: Ctx) -> int:
    """Daily refresh of the Sleeper player list (names, teams, injury status)."""
    async with ctx["sessionmaker"]() as db:
        return await upsert_platform_players(db, "sleeper", await nfl_source(ctx).fetch_players())


EASTERN = ZoneInfo("America/New_York")


def players_fetch_due(now: datetime) -> bool:
    """Sleeper asks for one full player-list fetch a day. Most days it runs at 09:15 UTC; on
    Sunday it waits until 11:45 Eastern, after the inactives for the 1 PM games (ADR-074). Eastern
    time is read with daylight saving, so the Sunday fetch is 15:45 or 16:45 UTC."""
    et = now.astimezone(EASTERN)
    if et.weekday() == 6:  # Sunday
        return et.hour == 11 and et.minute >= 30
    return now.astimezone(UTC).hour == 9 and now.minute < 30


async def scheduled_players_sync(ctx: Ctx) -> int | None:
    """The cron entry for the player-list fetch: runs `sync_players_job` only when it is due."""
    if not players_fetch_due(datetime.now(UTC)):
        return None
    return await sync_players_job(ctx)


async def news_job(ctx: Ctx) -> dict[str, Any]:
    """Every 3 hours (P4 step 10f, ADR-083): archive new Rotowire notes for every player the
    followed leagues project; shown on the screens, never a model input."""
    async with ctx["sessionmaker"]() as db, httpx.AsyncClient(timeout=20) as client:
        result = await news.refresh(db, client, datetime.now(UTC))
    log.info("news_refresh", **result)
    return result


async def return_dates_job(ctx: Ctx) -> dict[str, Any]:
    """Daily (P4 step 13c, ADR-089): ESPN's expected return date for every injured player, used
    by rest-of-season value."""
    async with ctx["sessionmaker"]() as db, httpx.AsyncClient(timeout=20) as client:
        result = await return_dates.refresh(db, client, datetime.now(UTC))
    log.info("return_dates", **result)
    return result


async def late_injury_job(ctx: Ctx) -> dict[str, Any]:
    """Every 15 minutes (P4 step 10d, ADR-074): game-day statuses from ESPN for teams kicking off
    within two hours; quiet otherwise."""
    async with ctx["sessionmaker"]() as db, httpx.AsyncClient(timeout=20) as client:
        result = await late_injuries.poll(db, client, datetime.now(UTC))
    if result.get("games"):
        log.info("late_injury_poll", **result)
    return result


async def sync_all_leagues(ctx: Ctx) -> int:
    """Hourly cron: enqueue a sync for every league somebody follows (skip ones already queued)."""
    async with ctx["sessionmaker"]() as db:
        leagues = (
            await db.scalars(
                select(League).where(League.id.in_(select(LeagueMembership.league_id)))
            )
        ).all()
        await expire_stale_runs(db, kind="sync_league")  # a dead run isn't busy (P-28)
        busy = set(
            (
                await db.scalars(
                    select(SyncRun.league_id).where(
                        SyncRun.kind == "sync_league", SyncRun.status.in_(ACTIVE)
                    )
                )
            ).all()
        )
        count = 0
        for league in leagues:
            lid = league.id
            if lid in busy:
                continue
            # A private league whose followers all need to reconnect can't be read: skip it
            # rather than failing every hour (it resumes the moment someone reconnects).
            if league.platform == "espn" and not await espn_candidates(db, league):
                continue
            run = await create_run(db, "sync_league", league_id=lid)
            await ctx["redis"].enqueue_job("sync_league_job", run.id, lid, _job_id=run.job_id)
            count += 1
    return count


async def live_update_job(ctx: Ctx) -> dict[str, Any]:
    """Every minute (P2, ADR-045): fresh scores and game clocks, but only while games are on."""
    async with ctx["sessionmaker"]() as db:
        used: dict[int, int | None] = {}  # league id -> account whose cookies this tick used

        async def resolve(league: League) -> LeagueAdapter | None:
            if league.platform != "espn":
                return adapter_for(ctx, league.platform)  # type: ignore[arg-type]
            candidates = await espn_candidates(db, league)
            if not candidates:  # every follower needs to reconnect: nothing to read with
                return None
            first = candidates[0]
            used[league.id] = first.account.id if first.account else None
            return adapter_for(ctx, "espn", first.access)

        async def invalid(league_id: int) -> None:
            await _mark(db, used.get(league_id), NEEDS_RECONNECT)

        result = await live_update(
            db, nfl_source(ctx), lambda s, w: fetch_week(s, w), resolve=resolve, on_invalid=invalid
        )
    if "skipped" not in result:
        get_logger("live").info("live_update", **result)
    return result
