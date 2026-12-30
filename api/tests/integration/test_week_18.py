"""NFL week 18: the fantasy season is over, the NFL's isn't. An ESPN league has no matchup
period for it, and its week 17 final must still be saved and read."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.espn import EspnHttp, adapter_factory
from app.db.models import League, LeagueMembership, Matchup, SeasonOdds, SyncRun, Team
from app.jobs.league_jobs import sync_league_job
from app.jobs.tracking import create_run
from tests import espn_fixtures as fx
from tests.conftest import auth_headers, make_user
from tests.sleeper_fixtures import fx as sleeper_fx

pytestmark = pytest.mark.integration

FINAL_WEEK = 17
LEAGUE_DOC, MATCHUP_DOC = fx.league_doc, fx.matchup_doc


def league_reply(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Four teams, all in the playoffs: one-week semi-finals in 16, the final in 17."""
    doc = LEAGUE_DOC(*args, **kwargs)
    schedule = doc["settings"]["scheduleSettings"]
    schedule.update(
        matchupPeriodCount=15,
        matchupPeriods={str(p): [p] for p in range(1, FINAL_WEEK + 1)},
        playoffTeamCount=4,
        playoffMatchupPeriodLength=1,
        playoffSeedingRule="TOTAL_POINTS_SCORED",
    )
    doc["scoringPeriodId"] = 18
    doc["status"]["currentMatchupPeriod"] = FINAL_WEEK
    for seed, team in enumerate(doc["teams"], start=1):
        team["playoffSeed"] = seed
    return doc


def season_reply(marked: bool, week: int) -> dict[str, Any]:
    """The season's matchups; team 1 beats 4 and then 2 in the final, 2 beats 3."""
    base = MATCHUP_DOC()

    def side(team: int, period: int, points: float) -> dict[str, Any]:
        return fx._side(team, {str(period): points}, points, with_roster=period == week)

    def game(period: int, n: int, home: int, away: int, **extra: Any) -> dict[str, Any]:
        low = 90.0 if period >= 16 else 100.0
        return {"id": period * 10 + n, "matchupPeriodId": period,
                "home": side(home, period, 120.0), "away": side(away, period, low),
                **extra}  # fmt: skip

    games = [game(p, n, h, a) for p in range(1, 16) for n, (h, a) in enumerate([(1, 2), (3, 4)])]
    for period, pairs in ((16, [(1, 4), (2, 3)]), (17, [(1, 2)])):
        for n, (home, away) in enumerate(pairs):
            winner = "HOME" if marked else "UNDECIDED"
            games.append(
                game(period, n, home, away, playoffTierType="WINNERS_BRACKET", winner=winner)
            )
    return base | {"settings": league_reply()["settings"], "schedule": games}


@pytest.fixture(params=[True, False], ids=["winner marked", "scores only"])
async def week_18(
    db: AsyncSession,
    ctx: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> AsyncIterator[dict[str, Any]]:
    marked: bool = request.param
    monkeypatch.setattr(fx, "league_doc", league_reply)
    monkeypatch.setattr(fx, "matchup_doc", lambda week=9: season_reply(marked, week))
    fx.mock_espn(router=ctx["router"])
    http = EspnHttp(retries=0)
    ctx["adapter_factories"] = {"espn": adapter_factory(http)}
    ctx["router"].get("/state/nfl").respond(json={**sleeper_fx("state"), "week": 18})
    league = League(platform="espn", external_id=fx.PUBLIC_LEAGUE, season=fx.SEASON, name="stub")
    db.add(league)
    await db.commit()
    yield {"ctx": ctx, "league": league}
    await http.aclose()


async def sync(db: AsyncSession, ctx: dict[str, Any], league: League) -> SyncRun:
    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)
    await db.refresh(run)
    await db.refresh(league)
    return run


async def results(db: AsyncSession) -> dict[str, tuple[str | None, int | None]]:
    rows = await db.execute(
        select(Team.external_id, SeasonOdds.result, SeasonOdds.out_round)
        .join(SeasonOdds, SeasonOdds.team_id == Team.id)
        .order_by(SeasonOdds.week)
    )
    return {team: (result, lost_in) for team, result, lost_in in rows}


ENDED = {"1": ("champion", None), "2": ("knocked", 2), "3": ("knocked", 1), "4": ("knocked", 1)}
SCREENS = ["lineup", "matchup", "scoreboard", "waivers", "rankings", "accuracy",
           "trades/rosters", "trades/suggestions"]  # fmt: skip


async def test_a_week_18_sync_finishes_and_names_the_champion(
    db: AsyncSession, week_18: dict[str, Any], client: httpx.AsyncClient
) -> None:
    ctx, league = week_18["ctx"], week_18["league"]

    run = await sync(db, ctx, league)

    assert run.status == "done", run.error
    assert (league.current_week, league.off_season) == (18, False)
    final = await db.scalar(
        select(Matchup).where(Matchup.league_id == league.id, Matchup.week == FINAL_WEEK)
    )
    assert final is not None and (final.home_score, final.away_score) == (120.0, 90.0)
    assert await results(db) == ENDED

    user = await make_user(db, "ana@example.com")
    team = await db.scalar(select(Team).where(Team.external_id == "1"))
    assert team is not None
    db.add(LeagueMembership(user_id=user.id, league_id=league.id, my_team_id=team.id))
    await db.commit()
    h = auth_headers(user.id)
    body = (await client.get("/api/v1/home", headers=h)).json()
    assert body["leagues"][0]["gauges"]["odds"]["result"] == "champion"
    codes = {
        s: (await client.get(f"/api/v1/leagues/{league.id}/{s}", headers=h)).status_code
        for s in SCREENS
    }
    assert {s: c for s, c in codes.items() if c >= 500} == {}

    # the NFL season ends: the champion stays, and nothing more is asked
    ctx["router"].get("/state/nfl").respond(
        json={**sleeper_fx("state"), "week": 1, "season_type": "post"}
    )
    assert (await sync(db, ctx, league)).status == "done"
    assert league.off_season and await results(db) == ENDED
