"""League sync into Postgres, the job wrappers, and one real Redis + ARQ worker run."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from arq import Retry
from arq.connections import RedisSettings, create_pool
from arq.worker import Worker
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import AdapterError, Bracket, ScheduledGame
from app.config import get_settings
from app.db.models import (
    League,
    LeagueMembership,
    LeagueSchedule,
    LeagueTransaction,
    Matchup,
    PlatformAccount,
    Player,
    PlayerWeekStats,
    RosterEntry,
    SeasonOdds,
    SyncRun,
    Team,
)
from app.jobs import league_jobs
from app.jobs.league_jobs import connect_sleeper, sync_all_leagues, sync_league_job
from app.jobs.tracking import create_run, stale_after
from app.services import home, season_odds
from app.services.projections import projection_pool
from app.services.sync import sync_league, upsert_platform_players
from tests.conftest import make_user
from tests.sleeper_fixtures import LEAGUE_ID, fx

pytestmark = pytest.mark.integration


async def count(db: AsyncSession, model: Any, *where: Any) -> int:
    return int(await db.scalar(select(func.count()).select_from(model).where(*where)) or 0)


# --------------------------------------------------------------------------- service
async def test_sync_league_writes_everything_and_is_idempotent(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    adapter = ctx["adapters"]["sleeper"]
    await upsert_platform_players(db, "sleeper", await adapter.fetch_players())

    for _ in range(2):  # second run must converge on the same rows
        league = await sync_league(db, adapter, LEAGUE_ID, current_week=9, history_weeks=[8])

    assert league.name == "Fixture League"
    assert league.scoring_rules["rec"] == 0.5
    assert league.current_week == 9 and league.last_synced_at is not None
    assert await count(db, Team, Team.league_id == league.id) == 12
    assert await count(db, Matchup, Matchup.week == 8) == 6
    assert await count(db, Matchup, Matchup.week == 9) == 6

    week8 = (await db.scalars(select(Matchup).where(Matchup.week == 8))).all()
    assert all(m.home_score and m.away_score for m in week8)

    total_rostered = sum(len(r["players"] or []) for r in fx("rosters"))
    assert await count(db, RosterEntry, RosterEntry.week == 9) == total_rostered
    starters_w8 = await count(db, RosterEntry, RosterEntry.week == 8, RosterEntry.is_starter)
    assert 0 < starters_w8 <= 12 * 9


# --------------------------------------------------------------------------- jobs
async def test_sync_stores_league_rules_waiver_order_and_transactions(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    """P2 (ADR-046): what waivers and trades need, stored on every sync, idempotently."""
    adapter = ctx["adapters"]["sleeper"]
    await upsert_platform_players(db, "sleeper", await adapter.fetch_players())
    for _ in range(2):
        league = await sync_league(db, adapter, LEAGUE_ID, current_week=9, history_weeks=[8])

    assert league.waiver_rules["kind"] == "faab" and league.waiver_rules["budget"] == 100
    assert league.season_rules["kind"] == "dynasty"
    assert league.season_rules["playoff_week_start"] == 15

    teams = (await db.scalars(select(Team).where(Team.league_id == league.id))).all()
    assert sorted(t.waiver_position for t in teams if t.waiver_position) == list(range(1, 13))

    txs = (
        await db.scalars(
            select(LeagueTransaction)
            .where(LeagueTransaction.league_id == league.id)
            .order_by(LeagueTransaction.created_at)
        )
    ).all()
    assert [(t.week, t.kind, t.status) for t in txs] == [
        (8, "waiver", "complete"),
        (8, "waiver", "failed"),
        (9, "trade", "complete"),
        (9, "free_agent", "complete"),
    ]
    assert txs[-1].drops == {"12457": "8"}


async def test_connect_job_links_account_and_lists_leagues(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    user = await make_user(db, "ana@example.com")
    run = await create_run(db, "sleeper_connect", requested_by=user.id)

    result = await connect_sleeper(ctx, run.id, user.id, "fixtureuser")

    assert result["season"] == 2026
    assert [lg["external_id"] for lg in result["leagues"]] == [LEAGUE_ID]
    acct = await db.scalar(select(PlatformAccount).where(PlatformAccount.user_id == user.id))
    assert acct is not None and acct.display_name == "fixtureuser"
    await db.refresh(run)
    assert run.status == "done" and run.result == result


async def test_connect_job_unknown_user_fails_without_retry(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    user = await make_user(db, "ana@example.com")
    run = await create_run(db, "sleeper_connect", requested_by=user.id)
    with pytest.raises(Exception, match="nobody"):
        await connect_sleeper(ctx, run.id, user.id, "nobody")
    await db.refresh(run)
    assert run.status == "failed" and "NotFoundOnPlatform" in (run.error or "")


async def test_sync_job_first_run_backfills_history(db: AsyncSession, ctx: dict[str, Any]) -> None:
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    result = await sync_league_job(ctx, run.id, league.id)

    assert result["league_id"] == league.id and result["week"] == 9
    # Every rostered player (313) plus the realistic free agents (P2 waivers) was projected.
    assert result["computed"] > 313
    assert result["rest_of_season"] == result["computed"]
    assert await count(db, Player) > 250  # players were stale (empty) so they were loaded
    # First sync back-fills weeks 1..8 plus the current week.
    weeks = (await db.scalars(select(Matchup.week).distinct())).all()
    assert sorted(weeks) == list(range(1, 10))
    await db.refresh(run)
    assert run.status == "done"
    assert await count(db, SeasonOdds, SeasonOdds.week == 9) == 12


async def test_odds_that_fail_never_fail_the_sync(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: Any, **__: Any) -> Any:
        raise RuntimeError("no odds today")

    monkeypatch.setattr(season_odds, "simulate_season", broken)
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    result = await sync_league_job(ctx, run.id, league.id)

    assert result["computed"] > 0
    await db.refresh(run)
    await db.refresh(league)
    assert run.status == "done"
    assert await count(db, SeasonOdds) == 0


def playoffs_from_week_9(ctx: dict[str, Any], **bracket: Any) -> Any:
    """The fixture league, but already in its playoffs; returns the bracket's route."""
    league = fx("league")
    league["settings"] = {**league["settings"], "playoff_week_start": 9}
    ctx["router"].get(f"/league/{LEAGUE_ID}").respond(json=league)
    return ctx["router"].get(f"/league/{LEAGUE_ID}/winners_bracket").respond(**bracket)


async def test_in_the_playoffs_the_sync_reads_the_bracket(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    route = playoffs_from_week_9(ctx, json=[])
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    await sync_league_job(ctx, run.id, league.id)

    assert route.called
    assert await count(db, SeasonOdds, SeasonOdds.result == "missed") == 4  # 8 of 12 make it


async def test_a_bracket_that_cannot_be_read_leaves_the_sync_done(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    playoffs_from_week_9(ctx, status_code=404)
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    await sync_league_job(ctx, run.id, league.id)

    await db.refresh(run)
    assert run.status == "done"
    assert await count(db, SeasonOdds) == 0


@pytest.mark.parametrize("fault", ["a week keeps failing", "unknown team", "a team twice"])
async def test_a_schedule_that_cannot_be_saved_costs_only_the_schedule(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    adapter = ctx["adapters"]["sleeper"]
    if fault == "a week keeps failing":
        ctx["router"].get(f"/league/{LEAGUE_ID}/matchups/12").respond(500)
    else:
        second = "999" if fault == "unknown team" else "3"
        away = [ScheduledGame(1, "1", "2"), ScheduledGame(1, "1", second)]

        async def bad(*_: Any) -> list[ScheduledGame]:
            return away

        monkeypatch.setattr(adapter, "fetch_schedule", bad)
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    result = await sync_league_job(ctx, run.id, league.id)

    assert result["computed"] > 0
    await db.refresh(run)
    await db.refresh(league)
    assert run.status == "done" and league.last_synced_at is not None
    assert await count(db, RosterEntry, RosterEntry.week == 9) > 0
    assert await count(db, Matchup, Matchup.week == 8) == 6
    assert await count(db, LeagueSchedule) == 0


@pytest.mark.parametrize("season_type", ["post", "off", "pre"])
async def test_no_odds_outside_the_nfl_regular_season(
    db: AsyncSession, ctx: dict[str, Any], season_type: str
) -> None:
    ctx["router"].get("/state/nfl").respond(json={**fx("state"), "season_type": season_type})
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    await sync_league_job(ctx, run.id, league.id)

    await db.refresh(run)
    await db.refresh(league)
    assert run.status == "done" and league.off_season
    assert await count(db, SeasonOdds) == 0


async def test_sync_job_refetches_past_weeks_not_synced_after_they_ended(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    """The worker runs on game days only, so a week can end with no sync, or with only a
    mid-Sunday one. Each sync fetches every past week after the last one it stored once over."""
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)
    await db.refresh(league)
    assert league.final_through_week == 8  # week 9 is current

    # Say weeks 5 to 8 were last seen mid-game: week 5's roster is gone and 4 is the last final.
    team_ids = select(Team.id).where(Team.league_id == league.id)
    await db.execute(
        delete(RosterEntry).where(RosterEntry.week == 5, RosterEntry.team_id.in_(team_ids))
    )
    league.final_through_week = 4
    await db.commit()

    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)

    week5 = await db.scalar(
        select(func.count())
        .select_from(RosterEntry)
        .where(RosterEntry.week == 5, RosterEntry.team_id.in_(team_ids))
    )
    assert week5 and week5 > 0
    await db.refresh(league)
    assert league.final_through_week == 8


async def test_sync_job_transient_failure_requeues(db: AsyncSession, ctx: dict[str, Any]) -> None:
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)
    ctx["router"].get("/state/nfl").respond(503)

    with pytest.raises(Retry):
        await sync_league_job(ctx, run.id, league.id)
    await db.refresh(run)
    assert run.status == "queued" and "503" in (run.error or "")

    ctx["job_try"] = 3  # last attempt: now it is recorded as failed
    with pytest.raises(Exception, match="503"):
        await sync_league_job(ctx, run.id, league.id)
    await db.refresh(run)
    assert run.status == "failed"


async def test_hourly_cron_enqueues_each_followed_league_once(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    user = await make_user(db, "ana@example.com")
    followed = League(platform="sleeper", external_id="1", season=2026, name="A")
    orphan = League(platform="sleeper", external_id="2", season=2026, name="nobody follows")
    db.add_all([followed, orphan])
    await db.flush()
    db.add(LeagueMembership(user_id=user.id, league_id=followed.id))
    await db.commit()

    enqueued: list[tuple[Any, ...]] = []

    class FakeRedis:
        async def enqueue_job(self, *args: Any, **kwargs: Any) -> None:
            enqueued.append(args)

    ctx["redis"] = FakeRedis()
    assert await sync_all_leagues(ctx) == 1
    assert await sync_all_leagues(ctx) == 0  # still queued: not enqueued twice
    assert [a[2] for a in enqueued] == [followed.id]


async def test_hourly_cron_resyncs_a_league_whose_run_died(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    # P-28: a run the worker never finished must not skip the league every hour forever.
    user = await make_user(db, "ana@example.com")
    league = League(platform="sleeper", external_id="1", season=2026, name="A")
    db.add(league)
    await db.flush()
    db.add(LeagueMembership(user_id=user.id, league_id=league.id))
    old = datetime.now(UTC) - stale_after("sync_league") - timedelta(minutes=1)
    dead = SyncRun(kind="sync_league", league_id=league.id, status="running", created_at=old)
    db.add(dead)
    await db.commit()

    enqueued: list[tuple[Any, ...]] = []

    class FakeRedis:
        async def enqueue_job(self, *args: Any, **kwargs: Any) -> None:
            enqueued.append(args)

    ctx["redis"] = FakeRedis()
    assert await sync_all_leagues(ctx) == 1
    await db.refresh(dead)
    assert dead.status == "failed"


# --------------------------------------------------------------------------- real queue
async def test_real_redis_and_worker_run_a_sync(db: AsyncSession, ctx: dict[str, Any]) -> None:
    """End to end through Redis: enqueue like the API does, run an ARQ worker in burst mode."""
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)

    redis_settings = RedisSettings.from_dsn(get_settings().redis_url.rsplit("/", 1)[0] + "/15")
    pool = await create_pool(redis_settings)
    await pool.flushdb()
    try:
        await pool.enqueue_job("sync_league_job", run.id, league.id, _job_id=run.job_id)

        async def startup(worker_ctx: dict[str, Any]) -> None:
            worker_ctx.update(sessionmaker=ctx["sessionmaker"], adapters=ctx["adapters"])

        worker = Worker(
            functions=[sync_league_job],
            redis_pool=pool,
            burst=True,
            on_startup=startup,  # type: ignore[arg-type]
            handle_signals=False,
            poll_delay=0.05,
        )
        await worker.main()
        assert worker.jobs_complete == 1 and worker.jobs_failed == 0
    finally:
        await pool.flushdb()
        await pool.aclose()

    run_after = await db.scalar(
        select(SyncRun).where(SyncRun.id == run.id).execution_options(populate_existing=True)
    )
    assert run_after is not None and run_after.status == "done"
    assert await count(db, Team) == 12


# --------------------------------------------------------------------------- first-run ingest
async def test_empty_database_queues_one_full_nflverse_load(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    from app.jobs.nfl_jobs import INITIAL_INGEST_JOB_ID, enqueue_initial_ingest

    queued: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    class FakeRedis:
        async def enqueue_job(self, *args: Any, **kwargs: Any) -> None:
            queued.append((args, kwargs))

    ctx["redis"] = FakeRedis()
    assert await enqueue_initial_ingest(ctx) is True
    # (function name, run_id=None, full=True): every season, tracked under a fixed job id
    assert queued == [
        (("ingest_nflverse_job", None, True), {"_job_id": INITIAL_INGEST_JOB_ID}),
    ]


async def test_existing_stats_mean_no_initial_load(db: AsyncSession, ctx: dict[str, Any]) -> None:
    from app.jobs.nfl_jobs import enqueue_initial_ingest

    db.add(
        PlayerWeekStats(
            gsis_id="00-1", season=2026, week=1, season_type="REG", position="WR", stats={}
        )
    )
    await db.commit()

    class FailingRedis:
        async def enqueue_job(self, *args: Any, **kwargs: Any) -> None:
            raise AssertionError("must not queue a load when data exists")

    ctx["redis"] = FailingRedis()
    assert await enqueue_initial_ingest(ctx) is False


async def test_a_failed_ingest_does_not_stop_the_next_catch_up(db: AsyncSession) -> None:
    # P-29: catch-up after a failed ingest queues it again; a queued or done one still counts.
    from app.scripts.catch_up import last_counted_ingest

    t0 = datetime(2026, 12, 16, 20, 0, tzinfo=UTC)
    db.add(SyncRun(kind="ingest_nflverse", status="done", created_at=t0 - timedelta(days=1)))
    db.add(SyncRun(kind="ingest_nflverse", status="failed", created_at=t0))
    await db.commit()
    assert await last_counted_ingest(db) == t0 - timedelta(days=1)

    db.add(SyncRun(kind="ingest_nflverse", status="queued", created_at=t0 + timedelta(minutes=5)))
    await db.commit()
    assert await last_counted_ingest(db) == t0 + timedelta(minutes=5)


# --------------------------------------------------------------------------- schedule (P5)
async def schedule(db: AsyncSession, league: League) -> dict[int, int]:
    rows = await db.execute(
        select(LeagueSchedule.week, func.count())
        .where(LeagueSchedule.league_id == league.id)
        .group_by(LeagueSchedule.week)
    )
    return {week: n for week, n in rows}


async def test_sync_saves_the_regular_season_schedule_and_asks_once(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    adapter = ctx["adapters"]["sleeper"]
    await upsert_platform_players(db, "sleeper", await adapter.fetch_players())
    asked: list[list[int]] = []
    real = adapter.fetch_schedule

    async def spy(data: Any, weeks: Any) -> Any:
        asked.append(list(weeks))
        return await real(data, weeks)

    adapter.fetch_schedule = spy
    try:
        for _ in range(2):
            league = await sync_league(db, adapter, LEAGUE_ID, current_week=9)
    finally:
        adapter.fetch_schedule = real

    assert asked == [list(range(1, 15))]  # playoffs start week 15; the second sync asks nothing
    assert await schedule(db, league) == {w: 6 for w in range(1, 15)}
    team = await db.scalar(select(Team).where(Team.league_id == league.id, Team.external_id == "1"))
    assert team is not None and team.points_for > 0 and team.division is None


async def test_a_changed_pairing_this_week_reads_the_schedule_again(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    adapter = ctx["adapters"]["sleeper"]
    await upsert_platform_players(db, "sleeper", await adapter.fetch_players())
    league = await sync_league(db, adapter, LEAGUE_ID, current_week=9)
    teams = (await db.scalars(select(Team).where(Team.league_id == league.id))).all()
    ids = {t.external_id: t.id for t in teams}
    # as if the commissioner had changed this week since the schedule was saved
    await db.execute(
        delete(LeagueSchedule).where(
            LeagueSchedule.league_id == league.id, LeagueSchedule.week == 9
        )
    )
    db.add(LeagueSchedule(league_id=league.id, week=9, home_team_id=ids["1"], away_team_id=None))
    await db.commit()

    await sync_league(db, adapter, LEAGUE_ID, current_week=9)

    assert await schedule(db, league) == {w: 6 for w in range(1, 15)}


# --------------------------------------------------------------------------- second review
async def connected(db: AsyncSession) -> tuple[League, int]:
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)
    return league, run.id


async def test_the_odds_a_sync_just_made_count_as_current(
    db: AsyncSession, ctx: dict[str, Any]
) -> None:
    league, run_id = await connected(db)
    await sync_league_job(ctx, run_id, league.id)
    await db.refresh(league)
    team_id = await db.scalar(select(Team.id).where(Team.league_id == league.id).limit(1))

    assert team_id is not None

    odds = await home._odds(db, league, team_id, 9)  # real times: the run's and the rows'

    assert odds is not None and odds.playoffs is not None


async def test_a_past_league_is_marked_off_season_as_the_sync_is_saved(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx["router"].get("/state/nfl").respond(json={**fx("state"), "season_type": "post"})
    league, run_id = await connected(db)
    seen: list[bool] = []
    real_pool = projection_pool

    async def spy(session: AsyncSession, synced: League, week: int) -> Any:
        async with ctx["sessionmaker"]() as other:  # what Home would read at this moment
            now = await other.get(League, league.id)
            seen.append(now.off_season)
        return await real_pool(session, synced, week)

    monkeypatch.setattr(league_jobs, "projection_pool", spy)
    await sync_league_job(ctx, run_id, league.id)

    assert seen == [True]


async def test_a_slow_bracket_is_given_up_on(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    playoffs_from_week_9(ctx, json=[])

    async def slow(_: str) -> Bracket:
        await asyncio.sleep(1)
        return Bracket(())

    monkeypatch.setattr(ctx["adapters"]["sleeper"], "fetch_bracket", slow)
    monkeypatch.setattr(league_jobs, "BRACKET_SECONDS", 0.05, raising=False)
    league, run_id = await connected(db)

    await sync_league_job(ctx, run_id, league.id)

    assert await count(db, SeasonOdds) == 0


async def test_changed_pairings_that_cannot_be_read_again_give_no_odds(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    league, run_id = await connected(db)
    await sync_league_job(ctx, run_id, league.id)
    assert await count(db, SeasonOdds) > 0
    # what we saved for this week no longer matches what is being played
    mine = select(Team.id).where(Team.league_id == league.id).order_by(Team.id)
    ids = list(await db.scalars(mine))
    this_week = (LeagueSchedule.league_id == league.id, LeagueSchedule.week == 9)
    await db.execute(delete(LeagueSchedule).where(*this_week))
    db.add_all(
        LeagueSchedule(league_id=league.id, week=9, home_team_id=a, away_team_id=b)
        for a, b in zip(ids[:6], reversed(ids[6:]), strict=True)
    )
    await db.execute(delete(SeasonOdds))
    await db.commit()

    async def down(*_: Any) -> Any:
        raise AdapterError("no schedule today")

    monkeypatch.setattr(ctx["adapters"]["sleeper"], "fetch_schedule", down)
    again = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, again.id, league.id)

    assert await count(db, LeagueSchedule) == 0
    assert await count(db, SeasonOdds) == 0


# the NFL season is over: one results-only read of the bracket
def season_over(ctx: dict[str, Any], final: dict[str, Any], season_type: str = "post") -> Any:
    """Playoffs in weeks 16-18 (one game a week, two teams), after week 18."""
    league = fx("league")
    league["settings"] = {**league["settings"], "playoff_week_start": 18, "playoff_teams": 2}
    ctx["router"].get(f"/league/{LEAGUE_ID}").respond(json=league)
    ctx["router"].get("/state/nfl").respond(json={**fx("state"), "season_type": season_type})
    ctx["router"].get(f"/league/{LEAGUE_ID}/matchups/18").respond(
        json=[
            {"roster_id": 1, "matchup_id": 1, "points": 90.0, "players": [], "starters": []},
            {"roster_id": 2, "matchup_id": 1, "points": 80.0, "players": [], "starters": []},
        ]
    )
    game = {"r": 1, "m": 1, "t1": 1, "t2": 2, **final}
    return ctx["router"].get(f"/league/{LEAGUE_ID}/winners_bracket").respond(json=[game])


async def champions(db: AsyncSession) -> list[tuple[str, int]]:
    rows = await db.execute(
        select(Team.external_id, SeasonOdds.week)
        .join(SeasonOdds, SeasonOdds.team_id == Team.id)
        .where(SeasonOdds.result == "champion")
    )
    return [(ext, week) for ext, week in rows]


async def sync_again(db: AsyncSession, ctx: dict[str, Any], league_id: int) -> None:
    run = await create_run(db, "sync_league", league_id=league_id)
    await sync_league_job(ctx, run.id, league_id)


@pytest.mark.parametrize("final", [{"w": 1}, {}], ids=["marked", "by the scores"])
async def test_a_final_in_the_last_week_is_read_after_the_season(
    db: AsyncSession, ctx: dict[str, Any], final: dict[str, Any]
) -> None:
    route = season_over(ctx, final)
    league, run_id = await connected(db)

    await sync_league_job(ctx, run_id, league.id)
    await sync_again(db, ctx, league.id)

    assert await champions(db) == [("1", 18)]
    assert await count(db, SeasonOdds, SeasonOdds.title.is_not(None)) == 0
    assert route.call_count == 1  # settled: never asked again


@pytest.mark.parametrize(("season_type", "asked_next_day"), [("post", 2), ("off", 1)])
async def test_an_unsettled_final_is_not_asked_for_all_winter(
    db: AsyncSession, ctx: dict[str, Any], season_type: str, asked_next_day: int
) -> None:
    route = season_over(ctx, {}, season_type)
    ctx["router"].get(f"/league/{LEAGUE_ID}/matchups/18").respond(json=[])  # no scores either
    league, run_id = await connected(db)

    await sync_league_job(ctx, run_id, league.id)
    await sync_again(db, ctx, league.id)  # an hour later
    assert route.call_count == 1

    await db.refresh(league)
    assert league.results_read_at is not None
    league.results_read_at -= timedelta(days=1, minutes=1)
    await db.commit()
    await sync_again(db, ctx, league.id)
    assert route.call_count == asked_next_day


async def test_the_scores_are_still_read_after_a_refused_login_on_the_bracket(
    db: AsyncSession, ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    season_over(ctx, {"w": 1})
    real_bracket = league_jobs._bracket

    async def refused_first(*args: Any) -> Any:
        bracket = await real_bracket(*args)
        # what one follower's dead cookies leave behind, though the next one's worked
        await args[1].execute(select(1))
        await args[1].rollback()
        return bracket

    monkeypatch.setattr(league_jobs, "_bracket", refused_first)
    league, run_id = await connected(db)

    await sync_league_job(ctx, run_id, league.id)

    assert await champions(db) == [("1", 18)]
