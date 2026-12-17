"""Home endpoint end to end on the fixture league (P6, ADR-118 to ADR-122)."""

from typing import Any

import httpx
import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, LeagueMembership, Matchup, RosterEntry, Team
from app.model.value import starting_slots
from tests.conftest import auth_headers, make_user

pytestmark = pytest.mark.integration


async def test_home_gathers_the_league_with_gauges_and_items(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, team = projected["league"], projected["team"]
    resp = await client.get("/api/v1/home", headers=auth_headers(projected["user"].id))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert isinstance(body["recap_day"], bool)
    [home] = body["leagues"]
    assert home["league_id"] == league.id and home["problem"] is None and home["week"] == 9

    g = home["gauges"]
    teams = len((await db.scalars(select(Team).where(Team.league_id == league.id))).all())
    assert g["teams"] == teams and 1 <= g["place"] <= teams
    assert g["lineup_slots"] == len(starting_slots(league.roster_slots))
    assert g["lineup_best"] == g["lineup_slots"] - len(home["swaps"])
    assert g["strength_rank"] is not None and 1 <= g["strength_rank"] <= teams
    assert (g["wins"], g["losses"]) == (team.wins, team.losses)

    # The same swaps as the Lineup screen, and only items worth a point a week.
    h = auth_headers(projected["user"].id)
    lineup = (await client.get(f"/api/v1/leagues/{league.id}/lineup", headers=h)).json()
    assert [s["player_in"]["player_id"] for s in home["swaps"]] == [
        s["player_in"]["player_id"] for s in lineup["swaps"]
    ]
    assert home["swaps_gain"] == pytest.approx(sum(s["gain"] for s in lineup["swaps"]), abs=0.1)
    if home["waiver"] is not None:
        assert home["waiver"]["gain_per_week"] >= 1.0
    if home["trade"] is not None:
        assert home["trade"]["my_change_per_week"] >= 1.0
    expected = (1 if home["swaps"] else 0) + len(home["questionable"])
    expected += (home["waiver"] is not None) + (home["trade"] is not None)
    assert home["to_do"] == expected


async def test_home_recaps_last_week_with_the_top_scorer(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    league, team = projected["league"], projected["team"]
    other = await db.scalar(
        select(Team).where(Team.league_id == league.id, Team.id != team.id).limit(1)
    )
    assert other is not None
    # Week 8 (the fixture's own roster): replace the synced result with a 120-100 win.
    week8 = (
        await db.scalars(
            select(RosterEntry).where(RosterEntry.team_id == team.id, RosterEntry.week == 8)
        )
    ).all()
    assert week8
    await db.execute(delete(Matchup).where(Matchup.league_id == league.id, Matchup.week == 8))
    starters = [e.player_id for e in week8 if e.is_starter]
    points = {str(pid): 10.0 for pid in starters} | {str(starters[0]): 31.5}
    db.add(Matchup(league_id=league.id, week=8, home_team_id=team.id, away_team_id=other.id,
                   home_score=120.0, away_score=100.0, home_player_points=points))  # fmt: skip
    await db.commit()

    body = (await client.get("/api/v1/home", headers=auth_headers(projected["user"].id))).json()
    recap = body["leagues"][0]["recap"]
    assert recap is not None
    assert (recap["week"], recap["result"], recap["opponent_name"]) == (8, "won", other.name)
    assert (recap["my_score"], recap["opponent_score"]) == (120.0, 100.0)
    # The platform's own points per player decide the top scorer.
    assert (recap["top_player"]["player_id"], recap["top_points"]) == (starters[0], 31.5)
    if recap["call_started"] is not None:
        assert recap["call_started"]["player_id"] in starters and recap["call_gain"] > 0


async def test_home_says_why_a_league_is_empty_and_shows_only_my_leagues(
    db: AsyncSession, projected: dict[str, Any], client: httpx.AsyncClient
) -> None:
    user = projected["user"]
    unsynced = League(platform="sleeper", external_id="999", season=2026, name="Office")
    db.add(unsynced)
    await db.commit()
    db.add(LeagueMembership(user_id=user.id, league_id=unsynced.id))
    await db.commit()

    body = (await client.get("/api/v1/home", headers=auth_headers(user.id))).json()
    assert [h["name"] for h in body["leagues"]] == [projected["league"].name, "Office"]
    office = body["leagues"][1]
    assert office["problem"] == "not_synced" and office["gauges"] is None

    stranger = await make_user(db, "bo@example.com")
    body = (await client.get("/api/v1/home", headers=auth_headers(stranger.id))).json()
    assert body["leagues"] == []
    assert (await client.get("/api/v1/home")).status_code == 401
