"""Rankings endpoint on the fixture league (P4 step 13d)."""

from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Projection
from app.model.projection import MODEL_VERSION
from app.services.versions import CURRENT_VERSION
from tests.conftest import auth_headers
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
    for r in (await db.scalars(select(Projection).where(
            Projection.week == 9, Projection.model_version == MODEL_VERSION))).all():  # fmt: skip
        db.add(Projection(player_id=r.player_id, season=r.season, week=9,
                          scoring_key=r.scoring_key, points=r.points, p10=r.p10, p50=r.p50,
                          p90=r.p90, model_version=CURRENT_VERSION))  # fmt: skip
    await db.commit()
    body = await get(client, projected, "week")
    assert body["horizon_weeks"] == [9]
    points = [p["points_per_week"] for p in body["players"]]
    assert points and points == sorted(points, reverse=True)
    assert all(p["value"] is None for p in body["players"])  # rest of season only
