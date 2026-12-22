"""The Accuracy endpoint, filling in past weeks, and stats of players nflverse lists elsewhere."""

from datetime import UTC, datetime
from typing import Any

import httpx
import pandas as pd
import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    InjuryReport,
    LeagueMembership,
    Matchup,
    NflGame,
    Player,
    PlayerWeekStats,
    Projection,
    ProjectionGrade,
)
from app.jobs.league_jobs import fill_in_past_weeks_job
from app.model.ml.data import load_model_data
from app.model.ml.train import METHOD_VERSION, train_all
from app.services import past_weeks, trainings
from app.services.grading import grade_finished
from app.services.lineup_log import log_lineups
from app.services.past_weeks import project_weeks as real_project_weeks
from app.services.past_weeks import weeks_to_fill
from app.services.projections import compute_projections
from tests.conftest import auth_headers
from tests.integration.test_lineup_log import GREAT, roster, set_stats
from tests.integration.test_projections_and_views import BEFORE
from tests.unit.test_ml_train import TINY_GRID, table

pytestmark = pytest.mark.integration


async def accuracy(client: httpx.AsyncClient, world: dict[str, Any]) -> dict[str, Any]:
    r = await client.get(
        f"/api/v1/leagues/{world['league'].id}/accuracy", headers=auth_headers(world["user"].id)
    )
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


async def finish_week(db: AsyncSession, world: dict[str, Any], points: dict[int, float]) -> None:
    """Every game of the week goes final, everyone has a stat line, and the platform sends each
    rostered player's points."""
    await db.execute(update(NflGame).values(home_score=21, away_score=17))
    team = world["team"].id
    ids = list(await roster(db, team))
    scored = {str(pid): points.get(pid, 5.0) for pid in ids}
    await db.execute(
        update(Matchup).where(Matchup.home_team_id == team).values(home_player_points=scored)
    )
    await db.execute(
        update(Matchup).where(Matchup.away_team_id == team).values(away_player_points=scored)
    )
    for p in await db.scalars(select(Player).where(Player.id.in_(ids), Player.position != "DEF")):
        assert p.gsis_id is not None
        await db.merge(
            PlayerWeekStats(gsis_id=p.gsis_id, season=2026, week=9, season_type="REG",
                            position=p.position, team=p.nfl_team, opponent="XX",
                            stats={"receptions": 2.0})
        )  # fmt: skip
    await db.commit()
    await grade_finished(db, 2026)


@pytest.fixture
async def one_call(db: AsyncSession, world: dict[str, Any]) -> dict[str, Any]:
    """One bench receiver far better than the starters: the app has a call to make."""
    bench = [pid for pid, r in (await roster(db, world["team"].id)).items() if r.slot == "BN"]
    star = await db.scalar(
        select(Player.id).where(Player.id.in_(bench), Player.position == "WR").limit(1)
    )
    assert star is not None
    await set_stats(db, star, GREAT)
    await compute_projections(db, world["league"], 9, now=BEFORE)
    return {**world, "star": star}


async def test_before_the_first_graded_game_there_is_nothing_to_score(
    client: httpx.AsyncClient, world: dict[str, Any]
) -> None:
    a = await accuracy(client, world)
    assert (a["week"], a["games_left"], a["guess"], a["in_range"]) == (None, 0, None, None)
    assert a["calls"]["calls"] == [] and a["season_over"] is False


async def test_the_season_ends_with_the_leagues_own_last_week(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    await finish_week(db, one_call, {})
    assert (await accuracy(client, one_call))["season_over"] is False  # week 17 by default
    league = one_call["league"]
    league.season_rules = {"playoff_week_start": 8, "playoff_teams": 2}  # final: week 8
    await db.commit()
    assert (await accuracy(client, one_call))["season_over"] is True


async def test_a_skipped_saved_call_is_graded_with_the_platforms_points(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    star = one_call["star"]
    await db.execute(update(NflGame).values(kickoff_at=datetime(2099, 1, 1, tzinfo=UTC)))
    await db.commit()
    await log_lineups(db, one_call["league"], 9)
    await finish_week(db, one_call, {star: 20.0})
    a = await accuracy(client, one_call)
    name = await db.scalar(select(Player.name).where(Player.id == star))
    call = next(c for c in a["calls"]["calls"] if c["player_in"] == name)
    assert (call["source"], call["made"], call["gain"]) == ("saved", False, 15.0)
    assert a["week"] == 9 and a["calls"]["week_checked"] and a["calls"]["pending"] == 0
    assert a["calls"]["right"] >= 1
    assert 0 <= a["in_range"] <= 1 and a["guess"] is None  # no earlier graded week


async def test_a_week_nobody_watched_is_replayed(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    await finish_week(db, one_call, {one_call["star"]: 20.0})
    a = await accuracy(client, one_call)
    assert a["calls"]["calls"] and all(
        c["source"] == "replay" and c["made"] is None for c in a["calls"]["calls"]
    )


async def test_a_late_scratch_makes_no_call_but_a_known_absence_does(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    """The past holds no projection for a player who did not play: only what the injury report
    said before the game may count against starting him."""
    team = one_call["team"].id
    await finish_week(db, one_call, {})
    first = (await accuracy(client, one_call))["calls"]["calls"]
    out_name = next(c["player_out"] for c in first if c["player_out"])
    ids = list(await roster(db, team))
    out = await db.scalar(select(Player).where(Player.id.in_(ids), Player.name == out_name))
    assert out is not None and out.gsis_id is not None
    await db.execute(delete(Projection).where(Projection.player_id == out.id))
    await db.commit()

    names = [c["player_out"] for c in (await accuracy(client, one_call))["calls"]["calls"]]
    assert out_name not in names
    db.add(InjuryReport(gsis_id=out.gsis_id, season=2026, week=9, report_status="Out"))
    await db.commit()
    names = [c["player_out"] for c in (await accuracy(client, one_call))["calls"]["calls"]]
    assert out_name in names


async def test_a_call_waits_for_both_games(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    await finish_week(db, one_call, {})
    settled = len((await accuracy(client, one_call))["calls"]["calls"])
    team = await db.scalar(select(Player.nfl_team).where(Player.id == one_call["star"]))
    await db.execute(
        update(NflGame)
        .where((NflGame.home == team) | (NflGame.away == team))
        .values(home_score=None, away_score=None)
    )
    await db.commit()
    a = await accuracy(client, one_call)
    assert a["games_left"] == 1 and a["calls"]["pending"] >= 1
    assert len(a["calls"]["calls"]) == settled - a["calls"]["pending"]


async def test_only_players_who_played_count_and_backtest_weeks_are_named(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    await finish_week(db, one_call, {})
    await db.execute(update(Projection).values(source="backtest", frozen=True))
    await db.commit()
    a = await accuracy(client, one_call)
    assert a["rebuilt_weeks"] == [9]
    await db.execute(delete(PlayerWeekStats))  # nobody but the defenses played
    await db.commit()
    await db.execute(
        delete(Projection).where(
            Projection.player_id.in_(select(Player.id).where(Player.position == "DEF"))
        )
    )
    await db.commit()
    assert (await accuracy(client, one_call))["week"] is None


async def test_no_team_picked_still_shows_the_projections(
    db: AsyncSession, client: httpx.AsyncClient, one_call: dict[str, Any]
) -> None:
    await finish_week(db, one_call, {})
    await db.execute(update(LeagueMembership).values(my_team_id=None))
    await db.commit()
    a = await accuracy(client, one_call)
    assert a["calls"] is None and a["week"] == 9 and a["in_range"] is not None


# --------------------------------------------------------------------------- filling in (ADR-159)
@pytest.fixture
async def a_past_week(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> dict[str, Any]:
    """Week 9 is over and the app never projected it. The projection math is a stand-in (unit
    tested elsewhere): 10 points for every player who played."""
    await db.execute(delete(Projection))
    await finish_week(db, world, {})
    models = train_all(table(), [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)
    row = await trainings.store(db, models, season=2026, week=8)

    def stand_in(data: Any, season: int, blocks: Any, rules: Any) -> pd.DataFrame:
        s = data.stats
        s = s[(s["season"] == season) & s["week"].isin([w for _, ws in blocks for w in ws])]
        out: pd.DataFrame = s[["gsis_id", "week", "position"]].assign(
            proj=10.0, p_play=1.0, expected=10.0
        )
        return out

    monkeypatch.setattr(past_weeks, "project_weeks", stand_in)
    return {**world, "training": row}


async def test_a_missed_week_is_filled_in_once(
    db: AsyncSession, client: httpx.AsyncClient, a_past_week: dict[str, Any]
) -> None:
    league, training = a_past_week["league"], a_past_week["training"]
    # a candidate is never used: only trainings the gate accepted, or made for past weeks
    assert await weeks_to_fill(db, league) == {}
    training.status = "past_weeks"
    await db.commit()
    assert await weeks_to_fill(db, league) == {9: training.id}
    assert (await accuracy(client, a_past_week))["filling_in"] is True

    done = await past_weeks.fill_in(db, league)
    assert done["weeks"] == [9] and done["rows"] > 0 and done["graded"] > 0
    rows = (await db.scalars(select(Projection))).all()
    assert all((r.source, r.frozen, r.model_version) == ("backtest", True, METHOD_VERSION)
               for r in rows)  # fmt: skip
    a = await accuracy(client, a_past_week)
    assert (a["filling_in"], a["week"], a["rebuilt_weeks"]) == (False, 9, [9])
    assert await past_weeks.fill_in(db, league) == {"weeks": [], "rows": 0}


async def test_a_week_with_no_player_games_yet_fills_nothing(
    db: AsyncSession, a_past_week: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    a_past_week["training"].status = "past_weeks"
    await db.commit()
    data = await load_model_data(db, [2025, 2026])
    assert real_project_weeks(data, 2026, [], {}).empty  # no blocks: an empty frame, no error
    monkeypatch.setattr(past_weeks, "project_weeks", lambda *_: pd.DataFrame())
    assert await past_weeks.fill_in(db, a_past_week["league"]) == {"weeks": [], "rows": 0}


async def test_a_training_that_saw_the_week_never_projects_it(
    db: AsyncSession, a_past_week: dict[str, Any]
) -> None:
    training = a_past_week["training"]
    training.status, training.data_week = "live", 9
    await db.commit()
    assert await weeks_to_fill(db, a_past_week["league"]) == {}


async def test_an_unfinished_week_is_not_filled_in(
    db: AsyncSession, a_past_week: dict[str, Any]
) -> None:
    a_past_week["training"].status = "live"
    game = await db.scalar(select(NflGame).where(NflGame.week == 9).limit(1))
    assert game is not None
    game.home_score = None
    await db.commit()
    assert await weeks_to_fill(db, a_past_week["league"]) == {}


async def test_the_job_ignores_a_league_that_is_gone(ctx: dict[str, Any]) -> None:
    assert await fill_in_past_weeks_job(ctx, 999_999) == {"weeks": [], "rows": 0}


async def test_the_missing_trainings_are_made_once(
    db: AsyncSession, a_past_week: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    models = train_all(table(), [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)
    monkeypatch.setattr(trainings, "train_with_team", lambda *a: models)
    made = await past_weeks.train_for_past_weeks(db, 2026)
    assert [(t.data_week, t.status) for t in made] == [
        (0, "past_weeks"), (4, "past_weeks"), (8, "past_weeks")
    ]  # fmt: skip
    assert await past_weeks.train_for_past_weeks(db, 2026) == []


# --------------------------------------------------------------------------- M-44
async def test_a_fullbacks_zero_is_graded_again_once_his_stats_arrive(
    db: AsyncSession, one_call: dict[str, Any]
) -> None:
    star = await db.get(Player, one_call["star"])
    assert star is not None and star.gsis_id is not None
    await db.execute(delete(PlayerWeekStats).where(PlayerWeekStats.gsis_id == star.gsis_id))
    await db.execute(update(NflGame).values(home_score=21, away_score=17))
    await db.commit()
    await grade_finished(db, 2026)

    async def actual() -> float | None:
        return await db.scalar(
            select(ProjectionGrade.actual_points)
            .join(Projection, Projection.id == ProjectionGrade.projection_id)
            .where(Projection.player_id == star.id)
        )

    assert await actual() == 0.0
    db.add(PlayerWeekStats(gsis_id=star.gsis_id, season=2026, week=9, season_type="REG",
                           position="FB", team=star.nfl_team, opponent="XX",
                           stats={"receiving_yards": 80.0}))  # fmt: skip
    await db.commit()
    assert await grade_finished(db, 2026) == 1
    assert await actual() == pytest.approx(8.0)
    assert await grade_finished(db, 2026) == 0


async def test_the_model_never_sees_other_positions(db: AsyncSession, world: Any) -> None:
    from app.services.history import load_stat_rows

    db.add(PlayerWeekStats(gsis_id="00-FB", season=2026, week=1, season_type="REG", position="FB",
                           team="SF", opponent="XX", stats={"carries": 3.0}))  # fmt: skip
    await db.commit()
    assert "00-FB" not in set((await load_stat_rows(db, [2026]))["gsis_id"])
