"""Rankings endpoint on the fixture league (P4 step 13d)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LiveGame, Matchup, NflGame, Player, PlayerWeekStats, Projection
from app.model.projection import MODEL_VERSION
from app.services.versions import CURRENT_VERSION
from tests.conftest import auth_headers
from tests.integration.test_live import SEASON, WEEK, my_starters
from tests.integration.test_waivers import projected  # noqa: F401  (the shared fixture)

pytestmark = pytest.mark.integration


async def get(client: httpx.AsyncClient, w: dict[str, Any], horizon: str) -> dict[str, Any]:
    resp = await client.get(
        f"/api/v1/leagues/{w['league'].id}/rankings?horizon={horizon}",
        headers=auth_headers(w["user"].id),
    )
    assert resp.status_code == 200, resp.text
    body: dict[str, Any] = resp.json()
    return body


async def test_rest_of_season_ranks_by_value_over_the_last_starter(
    projected: dict[str, Any],  # noqa: F811
    client: httpx.AsyncClient,
) -> None:
    body = await get(client, projected, "ros")
    assert body["ready"] and body["horizon_weeks"] == list(range(9, 18))
    players = body["players"]
    overs = [p["over_last_starter"] for p in players]
    assert overs == sorted(overs, reverse=True)
    # 0-100 value: the best is 100, never rising down the list; below the last starter it falls
    # toward 0 on the S-curve (ADR-091), under the value of anyone above him
    values = [p["value"] for p in players]
    assert values[0] == 100 and values == sorted(values, reverse=True)
    above = [v for p, v in zip(players, values, strict=True) if p["over_last_starter"] > 0]
    below = [v for p, v in zip(players, values, strict=True) if p["over_last_starter"] <= 0]
    assert below and all(0 <= v < 40 for v in below) and min(above) >= max(below)
    # position ranks count 1, 2, 3 ... within each position, in list order
    seen: dict[str, int] = {}
    for p in players:
        pos = p["player"]["position"]
        seen[pos] = seen.get(pos, 0) + 1
        assert p["position_rank"] == seen[pos]
    assert {"QB", "RB", "WR", "TE"} <= set(seen)
    # owners: mine tagged, free agents untagged
    mine = [p for p in players if p["is_mine"]]
    assert mine and all(p["team_name"] for p in mine)
    assert any(p["team_name"] is None for p in players)


async def test_this_week_ranks_by_projection(
    db: AsyncSession,
    projected: dict[str, Any],  # noqa: F811
    client: httpx.AsyncClient,
) -> None:
    # the fixture projects with 1.0.0 only: copy week 9 as the screens' version
    await copy_week_9_as_current(db)
    body = await get(client, projected, "week")
    assert body["horizon_weeks"] == [9]
    points = [p["points_per_week"] for p in body["players"]]
    assert points and points == sorted(points, reverse=True)
    assert all(p["value"] is None for p in body["players"])  # rest of season only
    # before kickoff: every game upcoming (None: a bye or no team), nothing scored yet
    states = {p["game_state"] for p in body["players"]}
    assert "upcoming" in states and states <= {"upcoming", None}
    assert all(p["scored"] is None for p in body["players"])


async def copy_week_9_as_current(db: AsyncSession) -> None:
    # the fixture projects with 1.0.0 only: copy week 9 as the screens' version
    for r in (await db.scalars(select(Projection).where(
            Projection.week == 9, Projection.model_version == MODEL_VERSION))).all():  # fmt: skip
        db.add(Projection(player_id=r.player_id, season=r.season, week=9,
                          scoring_key=r.scoring_key, points=r.points, p10=r.p10, p50=r.p50,
                          p90=r.p90, model_version=CURRENT_VERSION))  # fmt: skip
    await db.commit()


async def test_rest_of_season_has_no_game_state(
    projected: dict[str, Any],  # noqa: F811
    client: httpx.AsyncClient,
) -> None:
    body = await get(client, projected, "ros")
    assert all(p["game_state"] is None and p["scored"] is None for p in body["players"])


async def test_this_week_carries_points_scored_once_games_start(
    db: AsyncSession,
    projected: dict[str, Any],  # noqa: F811
    client: httpx.AsyncClient,
) -> None:
    """Owner, 2026-12-20: scored for players whose game has started, the projection for the
    rest. Rostered players read the platform's points like Lineup and Matchup; free agents have
    nothing to show until nflverse publishes."""
    await copy_week_9_as_current(db)
    starters = await my_starters(db, projected)
    kickoff = datetime.now(UTC) - timedelta(hours=2)
    await db.execute(update(NflGame).where(NflGame.week == WEEK).values(kickoff_at=kickoff))
    await db.execute(delete(LiveGame))
    for g in (await db.scalars(select(NflGame).where(NflGame.week == WEEK))).all():
        db.add(LiveGame(espn_id=f"x{g.home}", season=SEASON, week=WEEK, home=g.home,
                        away=g.away, kickoff_at=kickoff, state="in_progress", period=3,
                        clock_seconds=252.0, detail="4:12 - 3rd", home_score=14, away_score=7,
                        remaining_fraction=1 / 3, updated_at=datetime.now(UTC)))  # fmt: skip
    points = {str(p.id): 5.0 for p in starters}
    await db.execute(update(Matchup).where(Matchup.week == WEEK).values(
        home_player_points=points, away_player_points=points))  # fmt: skip
    await db.commit()

    body = await get(client, projected, "week")
    order = [p["player"]["player_id"] for p in body["players"]]
    by_id = {p["player"]["player_id"]: p for p in body["players"]}
    live_mine = [by_id[s.id] for s in starters if s.id in by_id and s.nfl_team]
    assert live_mine and all(p["game_state"] == "live" and p["scored"] == 5.0 for p in live_mine)
    free = [p for p in body["players"] if p["team_name"] is None and p["game_state"] == "live"]
    assert free and all(p["scored"] is None for p in free)  # no live source for free agents
    # the order stays by projection, not by points scored
    proj = [p["points_per_week"] for p in body["players"]]
    assert proj == sorted(proj, reverse=True)

    # Final, before nflverse publishes: the platform's number; then nflverse's for everyone.
    await db.execute(update(LiveGame).values(state="final", remaining_fraction=0.0, detail="Final"))
    await db.commit()
    body = await get(client, projected, "week")
    by_id = {p["player"]["player_id"]: p for p in body["players"]}
    assert all(by_id[p["player"]["player_id"]]["scored"] == 5.0 for p in live_mine)
    assert all(by_id[p["player"]["player_id"]]["game_state"] == "final" for p in free)
    final = {"home_score": 21, "away_score": 14}
    await db.execute(update(NflGame).where(NflGame.week == WEEK).values(**final))
    fa = await db.get(Player, free[0]["player"]["player_id"])
    assert fa is not None
    db.add(PlayerWeekStats(gsis_id=fa.gsis_id, season=SEASON, week=WEEK, season_type="REG",
                           position=fa.position, team=fa.nfl_team, opponent="XX",
                           stats={"rushing_yards": 100.0}))  # fmt: skip
    await db.commit()
    body = await get(client, projected, "week")
    by_id = {p["player"]["player_id"]: p for p in body["players"]}
    assert by_id[fa.id]["game_state"] == "final" and by_id[fa.id]["scored"] > 0
    others = [p for p in free[1:] if by_id[p["player"]["player_id"]]["scored"] is not None]
    assert others, "a final game with no stat row scores 0"
    assert [p["player"]["player_id"] for p in body["players"]] == order
