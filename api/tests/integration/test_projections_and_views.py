"""Projections end to end on the fixture league: compute -> freeze -> grade -> screens.

NFL data is synthetic but shaped like the real tables: every fixture player gets a gsis id,
eight weeks of history, and a week-9 game.
"""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pandas as pd
import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    League,
    LeagueMembership,
    NflGame,
    Player,
    PlayerStatusSnapshot,
    PlayerWeekStats,
    Projection,
    ProjectionGrade,
    SyncRun,
    Team,
)
from app.jobs.league_jobs import sync_league_job
from app.jobs.tracking import create_run
from app.model.projection import MODEL_VERSION
from app.services.grading import grade_finished
from app.services.projections import compute_projections
from tests.conftest import auth_headers, make_user
from tests.sleeper_fixtures import LEAGUE_ID

pytestmark = pytest.mark.integration
# Kickoff is always in the future relative to the real clock, because the screens use "now"
# to decide which players are locked. The compute steps pass explicit times around it.
KICKOFF = datetime.now(UTC).replace(microsecond=0) + timedelta(days=2)
BEFORE, AFTER = KICKOFF - timedelta(days=2, minutes=5), KICKOFF + timedelta(hours=4)


async def seed_nfl(db: AsyncSession) -> None:
    """gsis ids for every player, 8 weeks of stats, and a week-9 game for every team."""
    await db.execute(update(Player).values(gsis_id="G" + Player.sleeper_id))
    players = (await db.scalars(select(Player))).all()
    teams = sorted({p.nfl_team for p in players if p.nfl_team})
    for i in range(0, len(teams) - 1, 2):
        db.add(NflGame(game_id=f"g{i}", season=2026, week=9, game_type="REG", home=teams[i],
                       away=teams[i + 1], kickoff_at=KICKOFF))  # fmt: skip
    rows = []
    for p in players:
        for wk in range(1, 9):
            stats = (
                {"points_allowed": 20.0, "def_sacks": 2.0}
                if p.position == "DEF"
                else {"receptions": 4.0, "receiving_yards": 50.0, "passing_yards": 0.0,
                      "rushing_yards": 20.0 if p.position == "RB" else 0.0}
            )  # fmt: skip
            if p.position == "QB":
                stats = {"passing_yards": 250.0, "passing_tds": 2.0}
            rows.append(
                PlayerWeekStats(gsis_id=p.gsis_id, season=2026, week=wk, season_type="REG",
                                position=p.position, team=p.nfl_team, opponent="XX",
                                stats=stats, offense_snap_pct=0.7)
            )  # fmt: skip
    db.add_all(rows)
    await db.commit()


@pytest.fixture
async def world(db: AsyncSession, ctx: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
    league = League(platform="sleeper", external_id=LEAGUE_ID, season=2026, name="stub")
    db.add(league)
    await db.commit()
    run = await create_run(db, "sync_league", league_id=league.id)
    await sync_league_job(ctx, run.id, league.id)
    await seed_nfl(db)
    await db.refresh(league)
    user = await make_user(db, "ana@example.com")
    team = await db.scalar(select(Team).where(Team.league_id == league.id, Team.name == "Team 1"))
    assert team is not None
    db.add(LeagueMembership(user_id=user.id, league_id=league.id, my_team_id=team.id))
    await db.commit()
    await db.execute(delete(Projection))  # start each test without projections
    await db.commit()
    yield {"league": league, "user": user, "team": team}


async def test_projections_freeze_at_kickoff(db: AsyncSession, world: dict[str, Any]) -> None:
    league = world["league"]
    first = await compute_projections(db, league, 9, now=BEFORE)
    assert first["computed"] > 300
    before = {p.player_id: p.points for p in await db.scalars(select(Projection))}

    # New information arrives after kickoff: a monster week 8 for everyone.
    await db.execute(update(PlayerWeekStats).where(PlayerWeekStats.week == 8)
                     .values(stats={"receptions": 20.0, "receiving_yards": 300.0}))  # fmt: skip
    await db.commit()
    second = await compute_projections(db, league, 9, now=AFTER)

    db.expunge_all()
    after = {p.player_id: (p.points, p.frozen) for p in await db.scalars(select(Projection))}
    with_game = {pid for pid, (_, frozen) in after.items() if frozen}
    # Every player whose game started is frozen and unchanged; only players with no game
    # this week (bye: nothing to freeze) may be recomputed.
    assert second["frozen"] == len(with_game) and len(with_game) > 300
    assert second["computed"] == len(after) - len(with_game)
    assert {k: after[k][0] for k in with_game} == {k: before[k] for k in with_game}


async def test_grading_counts_only_genuine_predictions(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league = world["league"]
    await compute_projections(db, league, 9, now=BEFORE)
    # One projection pretends it was computed after kickoff (e.g. a late data fix).
    late = await db.scalar(select(Projection).limit(1))
    assert late is not None
    late.computed_at = AFTER
    await db.execute(update(NflGame).values(home_score=21, away_score=17))  # games final
    await db.commit()

    graded = await grade_finished(db, 2026)
    assert graded > 300
    assert await grade_finished(db, 2026) == 0  # idempotent
    grades = {g.projection_id: g for g in await db.scalars(select(ProjectionGrade))}
    assert grades[late.id].genuine is False
    assert sum(g.genuine for g in grades.values()) == graded - 1

    resp = await client.get(  # no live training in this world: only 1.0.0 rows
        f"/api/v1/leagues/{league.id}/accuracy?model_version={MODEL_VERSION}",
        headers=auth_headers(world["user"].id),
    )
    body = resp.json()
    assert resp.status_code == 200 and body["n"] == graded - 1
    assert body["weeks"][0]["week"] == 9 and 0 <= body["coverage_80"] <= 1


async def test_matchup_and_lineup_screens(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, user = world["league"], world["user"]
    h = auth_headers(user.id)
    # Make one bench player clearly better than every starter: the lineup should start them.
    lineup = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    bench_wr = next(b for b in lineup["bench"] if b["position"] in ("WR", "RB"))
    gsis = await db.scalar(select(Player.gsis_id).where(Player.id == bench_wr["player_id"]))
    await db.execute(update(PlayerWeekStats).where(PlayerWeekStats.gsis_id == gsis)
                     .values(stats={"receptions": 12.0, "receiving_yards": 180.0,
                                    "receiving_tds": 2.0}))  # fmt: skip
    await db.commit()
    await compute_projections(db, league, 9, now=BEFORE)

    matchup = await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)
    assert matchup.status_code == 200, matchup.text
    m = matchup.json()
    assert m["me"]["name"] == "Team 1" and m["opponent"] is not None
    assert len(m["me"]["starters"]) == 9
    assert all(s["projection"] is not None for s in m["me"]["starters"])
    assert 0 <= m["outlook"]["win_probability"] <= 1
    assert m["unsupported_rules"] == ["def_st_ff", "def_st_fum_rec", "st_ff", "st_fum_rec"]

    lineup = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    assert lineup["optimal_points"] > lineup["current_points"]
    ins = [s["player_in"]["player_id"] for s in lineup["swaps"]]
    assert bench_wr["player_id"] in ins
    swap = next(s for s in lineup["swaps"] if s["player_in"]["player_id"] == bench_wr["player_id"])
    assert swap["player_out"] is not None and swap["gain"] > 0
    assert lineup["win_probability_optimal"] >= lineup["win_probability_current"]

    detail = await client.get(
        f"/api/v1/players/{bench_wr['player_id']}/projection?league_id={league.id}&week=9",
        headers=h,
    )
    d = detail.json()
    assert detail.status_code == 200
    assert d["factors"][0]["name"] == "baseline"
    # The season, Coming up and usage (ADR-150): eight past weeks in order, his rank among his
    # position, this week first with the same projection the sheet shows.
    s = d["season"]
    assert [g["week"] for g in s["games"]] == list(range(1, 9))
    assert s["stats_through"] == 8
    assert s["rank"] is not None and s["rank"] >= 1
    first = s["coming_up"][0]
    assert first["week"] == 9 and first["opponent"] is not None
    assert first["points"] == d["player"]["projection"]["points"]
    assert first["matchup"] is None  # every fixture game was against "XX": too few defenses
    assert [g["week"] for g in s["coming_up"]] == list(range(9, 19))  # through week 18 (ADR-152)
    assert {u["key"]: u["recent"] for u in s["usage"]}["snaps"] == 0.7


async def test_matchup_shows_both_benches_and_says_it_is_mine(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """ADR-131: benches folded under the starters, for both sides."""
    league, h = world["league"], auth_headers(world["user"].id)
    await compute_projections(db, league, 9, now=BEFORE)
    m = (await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)).json()
    assert m["mine"] is True
    for side in (m["me"], m["opponent"]):
        assert side["bench"], side["name"]
        starters = {p["player_id"] for p in side["starters"]}
        assert not starters & {p["player_id"] for p in side["bench"]}
        assert all(p["projection"] is not None for p in side["bench"] if p["game_status"] != "bye")


async def test_scoreboard_lists_every_game_of_the_week(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """ADR-132: Around the league, every matchup with scores, projections and the chance."""
    league, h = world["league"], auth_headers(world["user"].id)
    await compute_projections(db, league, 9, now=BEFORE)
    resp = await client.get(f"/api/v1/leagues/{league.id}/scoreboard?week=9", headers=h)
    assert resp.status_code == 200, resp.text
    b = resp.json()
    teams = (await db.scalars(select(Team).where(Team.league_id == league.id))).all()
    assert b["week"] == 9 and len(b["games"]) == len(teams) // 2
    assert sum(g["mine"] for g in b["games"]) == 1
    mine = next(g for g in b["games"] if g["mine"])
    assert world["team"].id in (mine["home"]["team_id"], mine["away"]["team_id"])
    for g in b["games"]:
        assert g["state"] == "upcoming"
        assert 0 <= g["win_probability"] <= 1
        assert g["home"]["projected_total"] > 0 and g["away"]["projected_total"] > 0
        assert g["home"]["record"] and g["home"]["name"]


async def test_any_pair_in_the_league_opens_from_either_team(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, h = world["league"], auth_headers(world["user"].id)
    await compute_projections(db, league, 9, now=BEFORE)
    board = (await client.get(f"/api/v1/leagues/{league.id}/scoreboard?week=9", headers=h)).json()
    other = next(g for g in board["games"] if not g["mine"])
    url = f"/api/v1/leagues/{league.id}/matchup?week=9&team_id={other['home']['team_id']}"
    m = (await client.get(url, headers=h)).json()
    assert m["mine"] is False
    assert m["me"]["team_id"] == other["home"]["team_id"]
    assert m["opponent"]["team_id"] == other["away"]["team_id"]
    assert m["outlook"]["win_probability"] == pytest.approx(other["win_probability"], abs=1e-4)
    # The user's own team through team_id is still theirs.
    url = f"/api/v1/leagues/{league.id}/matchup?week=9&team_id={world['team'].id}"
    assert (await client.get(url, headers=h)).json()["mine"] is True
    # A team from no league of theirs is not found.
    bad = await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9&team_id=999999", headers=h)
    assert bad.status_code == 404


async def test_screens_need_my_team(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    await db.execute(update(LeagueMembership).values(my_team_id=None))
    await db.commit()
    resp = await client.get(
        f"/api/v1/leagues/{world['league'].id}/matchup", headers=auth_headers(world["user"].id)
    )
    assert resp.status_code == 409 and resp.json()["code"] == "team_not_chosen"


async def test_player_sheet_season_finds_his_games_under_another_position(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """Review fix: nflverse may file him under another position (a fullback listed as RB by the
    platform); his season, usage and rank must still come back."""
    league, h = world["league"], auth_headers(world["user"].id)
    rb = await db.scalar(select(Player).where(Player.position == "RB").limit(1))
    assert rb is not None
    await db.execute(update(PlayerWeekStats).where(PlayerWeekStats.gsis_id == rb.gsis_id)
                     .values(position="FB"))  # fmt: skip
    await db.commit()
    await compute_projections(db, league, 9, now=BEFORE)
    d = (await client.get(f"/api/v1/players/{rb.id}/projection?league_id={league.id}&week=9",
                          headers=h)).json()  # fmt: skip
    assert len(d["season"]["games"]) == 8
    assert d["season"]["rank"] is not None
    assert d["season"]["usage"]


async def test_player_projection_is_tenant_scoped(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """The league is a query parameter here, so the path-based isolation test can't see it."""
    stranger = await make_user(db, "stranger@example.com")
    player_id = await db.scalar(select(Player.id).limit(1))
    resp = await client.get(
        f"/api/v1/players/{player_id}/projection?league_id={world['league'].id}",
        headers=auth_headers(stranger.id),
    )
    assert resp.status_code == 404 and resp.json()["code"] == "league_not_found"
    assert (await db.scalars(select(SyncRun))).all()  # (world fixture really synced)


# --------------------------------------------------------------------------- edge cases (step 14)
async def test_players_whose_games_have_started_are_locked_in_lineup_advice(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """Once a game kicks off you can't change that player in Sleeper, so the app never
    suggests moving anyone in or out, and the win chance doesn't pretend you can."""
    league, h = world["league"], auth_headers(world["user"].id)
    await compute_projections(db, league, 9, now=BEFORE)
    started = datetime.now(UTC) - timedelta(hours=1)  # kicked off an hour ago, not final
    await db.execute(update(NflGame).values(kickoff_at=started, home_score=None, away_score=None))
    await db.commit()

    lineup = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    statuses = {p["game_status"] for p in lineup["starters"] + lineup["bench"]}
    assert statuses <= {"in_progress", "bye"} and "in_progress" in statuses
    assert lineup["swaps"] == []  # everyone with a game is locked
    assert lineup["win_probability_optimal"] == lineup["win_probability_current"]

    matchup = (await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)).json()
    assert all(p["actual_points"] is None for p in matchup["me"]["starters"])  # no results yet


async def test_a_league_still_on_its_first_sync_says_so(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    await db.execute(update(League).values(current_week=None))
    await db.commit()
    resp = await client.get(
        f"/api/v1/leagues/{world['league'].id}/matchup", headers=auth_headers(world["user"].id)
    )
    assert resp.status_code == 409 and resp.json()["code"] == "not_synced"


async def test_missing_players_and_bad_weeks_get_clear_errors(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    lid, h = world["league"].id, auth_headers(world["user"].id)
    gone = await client.get(f"/api/v1/players/999999/projection?league_id={lid}", headers=h)
    assert gone.status_code == 404 and gone.json()["code"] == "player_not_found"
    for bad in (0, 19):
        resp = await client.get(f"/api/v1/leagues/{lid}/matchup?week={bad}", headers=h)
        assert resp.status_code == 422 and resp.json()["code"] == "invalid", bad


async def test_a_week_without_stored_rosters_returns_empty_lists_not_an_error(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """The web app turns this into "Week 18 isn't here yet"; it relies on 200 + empty."""
    lid, h = world["league"].id, auth_headers(world["user"].id)
    lineup = (await client.get(f"/api/v1/leagues/{lid}/lineup?week=18", headers=h)).json()
    assert lineup["starters"] == [] and lineup["bench"] == [] and lineup["swaps"] == []
    matchup = (await client.get(f"/api/v1/leagues/{lid}/matchup?week=18", headers=h)).json()
    assert matchup["me"]["starters"] == [] and matchup["opponent"] is None
    assert matchup["outlook"] is None


async def test_accuracy_is_empty_not_an_error_before_anything_is_graded(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    body = (
        await client.get(
            f"/api/v1/leagues/{world['league'].id}/accuracy",
            headers=auth_headers(world["user"].id),
        )
    ).json()
    assert body["n"] == 0 and body["mae"] is None and body["weeks"] == []


async def test_grades_use_the_leagues_own_scoring_on_the_real_stat_line(
    db: AsyncSession, world: dict[str, Any]
) -> None:
    league = world["league"]
    await compute_projections(db, league, 9, now=BEFORE)
    player = await db.scalar(
        select(Player).join(Projection, Projection.player_id == Player.id)
        .where(Player.position == "WR", Player.gsis_id.is_not(None)).limit(1)
    )  # fmt: skip
    assert player is not None and player.gsis_id is not None
    # 4 catches for 100 yards under the fixture league's half-PPR rules: 4 * 0.5 + 100 * 0.1
    db.add(PlayerWeekStats(gsis_id=player.gsis_id, season=2026, week=9, season_type="REG",
                           position="WR", team=player.nfl_team, opponent="XX",
                           stats={"receptions": 4.0, "receiving_yards": 100.0}))  # fmt: skip
    await db.execute(update(NflGame).values(home_score=21, away_score=17))
    await db.commit()

    assert await grade_finished(db, 2026) > 0
    graded = await db.scalar(
        select(ProjectionGrade.actual_points)
        .join(Projection, Projection.id == ProjectionGrade.projection_id)
        .where(Projection.player_id == player.id)
    )
    assert graded == pytest.approx(12.0)
    assert await grade_finished(db, 2026) == 0  # nothing left to grade


# --------------------------------------------------------------------------- model versions (M-01)
async def test_a_version_bump_does_not_make_past_weeks_disappear(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """Frozen rows keep their own version on screen, and Accuracy history stays reachable."""
    league, user = world["league"], world["user"]
    h = auth_headers(user.id)
    await compute_projections(db, league, 9, now=BEFORE)
    await compute_projections(db, league, 9, now=AFTER)  # games have started: rows freeze
    await db.execute(update(NflGame).values(home_score=21, away_score=17))  # games final
    await db.commit()
    await grade_finished(db, 2026)

    # The code moves to a new model version; every stored row now belongs to the old one.
    await db.execute(update(Projection).values(model_version="0.9.0"))
    await db.commit()

    matchup = (await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)).json()
    starters = matchup["me"]["starters"]
    assert starters and all(s["projection"] is not None for s in starters)
    assert matchup["model_version"] == "0.9.0"  # the version that froze what is shown

    # the new version has nothing graded yet: Accuracy shows the newest version that has
    now_version = await client.get(f"/api/v1/leagues/{league.id}/accuracy", headers=h)
    body = now_version.json()
    assert body["available_versions"] == ["0.9.0"]
    assert body["model_version"] == "0.9.0" and body["n"] > 0
    old = (
        await client.get(f"/api/v1/leagues/{league.id}/accuracy?model_version=0.9.0", headers=h)
    ).json()
    assert old["model_version"] == "0.9.0" and old["n"] > 0 and old["weeks"][0]["week"] == 9


async def test_backtest_rows_count_on_accuracy_labelled_and_stay_off_screens(
    db: AsyncSession, world: dict[str, Any], client: httpx.AsyncClient
) -> None:
    """ADR-087: rows filled in afterwards are graded, labelled on Accuracy, never on a matchup."""
    league, user = world["league"], world["user"]
    h = auth_headers(user.id)
    await compute_projections(db, league, 9, now=BEFORE)
    await db.execute(update(Projection).values(computed_at=AFTER))  # made after kickoff
    await db.execute(update(NflGame).values(home_score=21, away_score=17))
    await db.commit()
    await grade_finished(db, 2026)

    url = f"/api/v1/leagues/{league.id}/accuracy?model_version={MODEL_VERSION}"
    acc = (await client.get(url, headers=h)).json()
    assert acc["n"] == 0  # late live rows don't count

    await db.execute(update(Projection).values(source="backtest", frozen=True))
    await db.commit()
    acc = (await client.get(url, headers=h)).json()
    assert acc["n"] > 0 and acc["weeks"][0]["week"] == 9
    assert acc["weeks"][0]["source"] == "backtest"

    matchup = (await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)).json()
    assert all(s["projection"] is None for s in matchup["me"]["starters"])


async def test_status_snapshots_are_kept_only_when_something_changed(
    db: AsyncSession, world: dict[str, Any]
) -> None:
    """M-11: the app's injury and depth-chart knowledge is recorded for future model tests."""
    league = world["league"]
    t0 = datetime.now(UTC)  # still before the week-9 kickoff, and later than the sync's own run
    await compute_projections(db, league, 9, now=t0)
    first = len((await db.scalars(select(PlayerStatusSnapshot))).all())
    assert first > 300  # a row for every computed player

    await compute_projections(db, league, 9, now=t0 + timedelta(minutes=1))
    assert len((await db.scalars(select(PlayerStatusSnapshot))).all()) == first  # nothing changed

    player = await db.get(Player, await db.scalar(select(Projection.player_id).limit(1)))
    assert player is not None
    player.injury_status = "Questionable"
    await db.commit()
    await compute_projections(db, league, 9, now=t0 + timedelta(minutes=2))
    mine = (
        await db.scalars(
            select(PlayerStatusSnapshot)
            .where(PlayerStatusSnapshot.player_id == player.id)
            .order_by(PlayerStatusSnapshot.captured_at)
        )
    ).all()
    assert mine[-1].injury_status == "Questionable" and mine[-2].injury_status is None
    assert len((await db.scalars(select(PlayerStatusSnapshot))).all()) == first + 1


# --------------------------------------------------------------------------- shadow 2.0.0
async def live_stub_training(db: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> int:
    """A live training row, with 2.0.0's projection math replaced by a stand-in (the math is
    unit-tested; here only the wiring is checked): 10 points, 80% to play, for every player."""
    from app.model.ml.train import train_all
    from app.services import shadow, trainings
    from tests.unit.test_ml_train import TINY_GRID, table

    models = train_all(table(), [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)
    row = await trainings.store(db, models, season=2026, week=8)
    row.status = "live"
    await db.commit()

    def stand_in(models: Any, features: Any, rules: Any) -> Any:
        n = len(features)
        return pd.DataFrame({"points": [10.0] * n, "p_play": [0.8] * n, "expected": [8.0] * n})

    def reasons(
        models: Any, features: Any, history: Any, owner: Any, rules: Any, team: bool = False
    ) -> Any:
        return [[{"name": "usual", "value": 9.0, "effect": 0.0, "note": "His last 5 games"},
                 {"name": "role", "value": 1, "effect": 1.0, "note": "26% of targets lately"}]
                for _ in range(len(features))]  # fmt: skip

    def team_stand_in(models: Any, features: Any, rules: Any) -> Any:
        n = len(features)
        return pd.DataFrame({"points": [7.0] * n, "p_play": [1.0] * n, "expected": [7.0] * n})

    monkeypatch.setattr(shadow, "project", stand_in)
    monkeypatch.setattr(shadow, "project_team", team_stand_in)
    monkeypatch.setattr(shadow, "explain", reasons)
    return row.id


async def test_shadow_2_0_0_rows_sit_beside_1_0_0_and_freeze_with_them(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.model.ml.train import METHOD_VERSION

    training_id = await live_stub_training(db, monkeypatch)
    await compute_projections(db, world["league"], 9, now=BEFORE)
    db.expunge_all()
    rows = (await db.scalars(select(Projection))).all()
    v1 = {r.player_id: r for r in rows if r.model_version == MODEL_VERSION}
    v2 = {r.player_id: r for r in rows if r.model_version == METHOD_VERSION}
    positions = {p.id: p.position for p in await db.scalars(select(Player))}
    skill = {pid for pid in v1 if positions[pid] in ("QB", "RB", "WR", "TE")}
    assert skill and skill <= set(v2)  # every skill player 1.0.0 projected (all linked here)
    assert all(v2[p].factors[0]["name"] == "usual" for p in skill if v2[p].points == 10.0)  # step 9
    some = v2[next(iter(skill))]
    assert (some.points, some.p_play, some.expected, some.training_id) == (10.0, 0.8, 8.0,
                                                                           training_id)  # fmt: skip
    assert some.p10 < some.points < some.p90  # ranged by the league's scoring family
    # kickers and defenses come from the model too since 2.1.0 (ADR-088), ranged, explained
    kdef = [pid for pid in v1 if positions[pid] in ("K", "DEF")]
    assert kdef and all((v2[pid].points, v2[pid].p_play, v2[pid].training_id)
                        == (7.0, 1.0, training_id) for pid in kdef)  # fmt: skip
    assert all(v2[pid].factors[0]["name"] == "usual" for pid in kdef)
    assert all(v2[pid].p10 < 7.0 < v2[pid].p90 for pid in kdef)
    assert all(r.p_play is None and r.training_id is None for r in v1.values())

    await compute_projections(db, world["league"], 9, now=AFTER)  # kickoff: both freeze
    db.expunge_all()
    frozen = {(r.player_id, r.model_version) for r in await db.scalars(select(Projection))
              if r.frozen}  # fmt: skip
    # 2.0.0 freezes exactly the players 1.0.0 freezes (a team on a bye has no kickoff)
    frozen_v1 = {pid for pid, v in frozen if v == MODEL_VERSION and pid in skill}
    frozen_v2 = {pid for pid, v in frozen if v == METHOD_VERSION and pid in skill}
    assert frozen_v1 and frozen_v2 == frozen_v1


async def test_a_failing_2_0_0_never_touches_1_0_0(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.model.ml.train import METHOD_VERSION
    from app.services import projections

    await live_stub_training(db, monkeypatch)

    async def broken(*args: Any, **kw: Any) -> Any:
        raise RuntimeError("model files unreadable")

    monkeypatch.setattr(projections, "shadow_rows", broken)
    result = await compute_projections(db, world["league"], 9, now=BEFORE)
    db.expunge_all()
    versions = {r.model_version for r in await db.scalars(select(Projection))}
    assert result["computed"] > 300 and versions == {MODEL_VERSION} != {METHOD_VERSION}


async def test_without_a_live_training_only_1_0_0_is_projected(
    db: AsyncSession, world: dict[str, Any]
) -> None:
    await compute_projections(db, world["league"], 9, now=BEFORE)
    versions = {r.model_version for r in await db.scalars(select(Projection))}
    assert versions == {MODEL_VERSION}


async def test_screens_never_show_shadow_rows_but_the_preview_does(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The 10c bug: both versions frozen at kickoff tied; 1.0.0 must win (ADR-081, 10e)."""
    from app.model.ml.train import METHOD_VERSION
    from app.services import versions
    from app.services.views import load_week

    monkeypatch.setitem(versions.SHADOW, METHOD_VERSION, None)  # as before it shipped
    await live_stub_training(db, monkeypatch)
    await compute_projections(db, world["league"], 9, now=BEFORE)
    await compute_projections(db, world["league"], 9, now=AFTER)  # both versions freeze
    db.expunge_all()
    rows = (await db.scalars(select(Projection))).all()
    ids = {r.player_id for r in rows if r.model_version == METHOD_VERSION}
    shown = await load_week(db, world["league"], 9, ids)
    assert {r.model_version for r in shown.projections.values()} == {MODEL_VERSION}
    preview = await load_week(db, world["league"], 9, ids, preview=True)
    assert {r.model_version for r in preview.projections.values()} == {METHOD_VERSION}


async def test_a_game_day_status_and_the_chance_weighted_total_reach_the_screen(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services.views import load_week, player_line, projected_points

    await live_stub_training(db, monkeypatch)  # 2.0.0: 10 points, 80% to play
    await compute_projections(db, world["league"], 9, now=BEFORE)
    player = await db.scalar(select(Player).where(Player.position == "WR").limit(1))
    assert player is not None
    player.injury_status, player.gameday_status = "Questionable", "Out"
    player.gameday_season, player.gameday_week = 2026, 9
    await db.commit()
    w = await load_week(db, world["league"], 9, {player.id}, preview=True)
    w.now = BEFORE
    line = player_line(w, player.id, "WR")
    assert line.injury_status == "Out"  # the game-day status, not the weekly one
    assert line.projection is not None and line.projection.p_play == 0.8
    assert projected_points(line) == 8.0  # team totals use the chance-weighted value


# --------------------------------------------------------------------------- owner preview (10g)
async def test_only_an_owner_can_preview_and_then_the_screens_show_2_0_0(
    db: AsyncSession, client: httpx.AsyncClient, world: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    from app.config import get_settings
    from app.model.ml.train import METHOD_VERSION
    from app.services import versions

    monkeypatch.setitem(versions.SHADOW, METHOD_VERSION, None)  # as before it shipped
    await live_stub_training(db, monkeypatch)
    league = world["league"]
    await compute_projections(db, league, 9, now=BEFORE)
    h = auth_headers(world["user"].id)

    # not an owner: no switch, no preview
    me = (await client.get("/api/v1/me", headers=h)).json()
    assert me["is_owner"] is False and me["preview_model"] is False
    denied = await client.patch("/api/v1/me/preview", json={"on": True}, headers=h)
    assert denied.status_code == 403 and denied.json()["code"] == "not_owner"

    # the owner switches it on: Matchup and Lineup show 2.0.0 (with the chance he plays)
    monkeypatch.setattr(get_settings(), "owner_emails", "ANA@example.com, someone@else.com")
    on = (await client.patch("/api/v1/me/preview", json={"on": True}, headers=h)).json()
    assert on["is_owner"] is True and on["preview_model"] is True
    assert on["preview_version"] == METHOD_VERSION
    lineup = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    assert lineup["model_version"] == METHOD_VERSION
    assert any(s["projection"] and s["projection"]["p_play"] == 0.8 for s in lineup["starters"])
    matchup = (await client.get(f"/api/v1/leagues/{league.id}/matchup?week=9", headers=h)).json()
    assert matchup["model_version"] == METHOD_VERSION

    # the owner list changes: the stored switch is no longer honored
    monkeypatch.setattr(get_settings(), "owner_emails", "")
    back = (await client.get(f"/api/v1/leagues/{league.id}/lineup?week=9", headers=h)).json()
    assert back["model_version"] == MODEL_VERSION


async def test_with_nothing_in_shadow_the_preview_switch_changes_nothing(
    client: httpx.AsyncClient, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """After a version ships the owner's stored switch stays on but shows nothing different, and
    /me names no version, so the banner and the switch are hidden."""
    from app.config import get_settings
    from app.services import versions

    monkeypatch.setattr(versions, "SHADOW", {"2.0.0": BEFORE})  # every version shipped
    monkeypatch.setattr(get_settings(), "owner_emails", "ana@example.com")
    h = auth_headers(world["user"].id)
    on = (await client.patch("/api/v1/me/preview", json={"on": True}, headers=h)).json()
    assert on["preview_model"] is True and on["preview_version"] is None


async def test_last_practice_comes_from_this_weeks_report_or_last_weeks(
    db: AsyncSession, world: dict[str, Any]
) -> None:
    from app.db.models import InjuryReport
    from app.services.news import last_practice

    a, b, c = (await db.scalars(select(Player).where(Player.gsis_id.is_not(None)).limit(3))).all()
    db.add_all([
        InjuryReport(gsis_id=a.gsis_id, season=2026, week=9,
                     practice_status="Limited Participation in Practice"),
        InjuryReport(gsis_id=b.gsis_id, season=2026, week=8,  # this week's report not out yet
                     practice_status="Did Not Participate In Practice"),
        InjuryReport(gsis_id=b.gsis_id, season=2026, week=7,
                     practice_status="Full Participation in Practice"),
    ])  # fmt: skip
    await db.commit()
    got = await last_practice(db, [a, b, c], 2026, 9)
    assert got == {a.id: "Limited", b.id: "Did not practice"}  # c: nothing on any report


async def test_a_failed_explanation_keeps_the_projections(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.model.ml.train import METHOD_VERSION
    from app.services import shadow

    await live_stub_training(db, monkeypatch)

    def broken(*a: Any) -> Any:
        raise ValueError("boom")

    monkeypatch.setattr(shadow, "explain", broken)
    await compute_projections(db, world["league"], 9, now=BEFORE)
    v2 = (await db.scalars(select(Projection).where(
        Projection.model_version == METHOD_VERSION))).all()  # fmt: skip
    assert v2 and all(r.factors == [] for r in v2 if r.p_play is not None and r.points == 10.0)


async def test_once_shipped_the_screens_show_2_0_0(
    db: AsyncSession, world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR-087: rows computed after the ship time are shown; 1.0.0 fills in where 2.0.0 has
    none (kickers and defenses carry 2.0.0's label already)."""
    from app.model.ml.train import METHOD_VERSION
    from app.services import versions
    from app.services.views import load_week

    monkeypatch.setitem(versions.SHADOW, METHOD_VERSION, BEFORE - timedelta(minutes=1))
    await live_stub_training(db, monkeypatch)
    await compute_projections(db, world["league"], 9, now=BEFORE)
    rows = (await db.scalars(select(Projection))).all()
    ids = {r.player_id for r in rows}
    shown = await load_week(db, world["league"], 9, ids)
    assert {r.model_version for r in shown.projections.values()} == {METHOD_VERSION}
