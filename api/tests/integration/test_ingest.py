"""nflverse ingest into Postgres: idempotent per season, crosswalk links Sleeper players."""

from datetime import UTC, date, datetime

import polars as pl
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    DepthChartWeek,
    InjuryReport,
    NflGame,
    Player,
    PlayerBackground,
    PlayerWeekStats,
)
from app.services import ingest
from app.services.ingest import NflverseFrames

pytestmark = pytest.mark.integration


def frames(receiving_yards: float = 80.0, tier: int = 1) -> NflverseFrames:
    schedule = pl.DataFrame(
        {
            "game_id": ["2026_01_KC_LA"],
            "season": [2026],
            "week": [1],
            "game_type": ["REG"],
            "home": ["LA"],
            "away": ["KC"],
            "kickoff_at": [datetime(2026, 9, 13, 20, 25, tzinfo=UTC)],
            "home_score": [24],
            "away_score": [17],
        }
    )
    key = {"season": 2026, "week": 1, "season_type": "REG"}
    player_stats = pl.DataFrame(
        [
            key | {"gsis_id": "00-1", "name": "Puka", "position": "WR", "team": "LA",
                   "opponent": "KC", "receptions": 7.0, "receiving_yards": receiving_yards,
                   "rushing_yards": 0.0},
        ]
    )  # fmt: skip
    defense = pl.DataFrame(
        [key | {"gsis_id": "TEAM_LA", "name": "LA", "position": "DEF", "team": "LA",
                "opponent": "KC", "def_sacks": 3.0, "points_allowed": 17.0}]
    )  # fmt: skip
    snaps = pl.DataFrame({"gsis_id": ["00-1"], "season": [2026], "week": [1], "offense_pct": [0.9]})
    ids = pl.DataFrame({"gsis_id": ["00-1"], "sleeper_id": ["9001"], "espn_id": ["4426515"]})
    injuries = pl.DataFrame(
        {
            "gsis_id": ["00-1"],
            "season": [2026],
            "week": [1],
            "report_status": ["Questionable"],
            "roster_status": ["RES"],
            "practice_status": ["Limited"],
            "injury": [
                "Hamstring, Ankle, Knee, Shoulder, Concussion, Illness, Back, Foot, Calf, Groin"
            ],
        }
    )
    # a depth row for a player with no stats that week: kept (he was on the chart, didn't play)
    depth = pl.DataFrame(
        {"gsis_id": ["00-1", "00-2"], "season": [2026, 2026], "week": [1, 1],
         "depth_tier": [tier, 2]}
    )  # fmt: skip
    background = pl.DataFrame(
        {"gsis_id": ["00-1", "00-2"], "birth_date": [date(2001, 5, 29), None],
         "rookie_season": [2023, 2016], "draft_year": [2023, None],
         "draft_round": [5, None], "draft_pick": [177, None]},
        schema_overrides={"draft_year": pl.Int64, "draft_round": pl.Int64, "draft_pick": pl.Int64},
    )  # fmt: skip
    return NflverseFrames(
        schedule, player_stats, defense, snaps, ids, injuries, depth=depth, background=background
    )


async def test_ingest_is_idempotent_and_links_players(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    db.add_all(
        [
            Player(sleeper_id="9001", name="Puka Nacua", position="WR", nfl_team="LA"),
            Player(sleeper_id="LAR", name="Rams", position="DEF", nfl_team="LA"),
            Player(sleeper_id="7777", name="No nflverse id", position="WR"),
        ]
    )
    await db.commit()

    monkeypatch.setattr(ingest, "fetch_frames", lambda seasons: frames(80.0))
    first = await ingest.ingest_nflverse(db, [2026])
    monkeypatch.setattr(ingest, "fetch_frames", lambda seasons: frames(95.0, tier=2))  # fixes
    second = await ingest.ingest_nflverse(db, [2026])

    assert first["player_weeks"] == second["player_weeks"] == 2
    assert await db.scalar(select(func.count()).select_from(PlayerWeekStats)) == 2
    assert await db.scalar(select(func.count()).select_from(NflGame)) == 1

    wr = await db.get(PlayerWeekStats, ("00-1", 2026, 1))
    assert wr is not None
    assert wr.stats["receiving_yards"] == 95.0  # the re-run replaced, not duplicated
    assert "rushing_yards" not in wr.stats  # zeros are omitted
    assert wr.offense_snap_pct == 0.9

    links = dict((await db.execute(select(Player.sleeper_id, Player.gsis_id))).all())
    assert links == {"9001": "00-1", "LAR": "TEAM_LA", "7777": None}
    espn = dict((await db.execute(select(Player.sleeper_id, Player.espn_id))).all())
    assert espn["9001"] == "4426515"  # filled for headshots
    assert second["players_linked"] == 0  # nothing changed the second time
    assert first["injury_reports"] == second["injury_reports"] == 1  # replaced, not duplicated
    injury = await db.get(InjuryReport, ("00-1", 2026, 1))
    assert injury is not None and injury.report_status == "Questionable"
    assert injury.roster_status == "RES" and len(injury.injury or "") > 64  # long text fits

    assert first["depth_chart_weeks"] == second["depth_chart_weeks"] == 2
    assert await db.scalar(select(func.count()).select_from(DepthChartWeek)) == 2
    depth = await db.get(DepthChartWeek, ("00-1", 2026, 1))
    assert depth is not None and depth.depth_tier == 2  # replaced by the second run
    assert first["player_background"] == second["player_background"] == 2
    puka = await db.get(PlayerBackground, "00-1")
    assert puka is not None and puka.birth_date == date(2001, 5, 29) and puka.draft_pick == 177
    undrafted = await db.get(PlayerBackground, "00-2")
    assert undrafted is not None and undrafted.draft_round is None


async def test_an_empty_background_download_never_wipes_the_table(db: AsyncSession) -> None:
    db.add(PlayerBackground(gsis_id="00-1", rookie_season=2023))
    await db.commit()
    empty = pl.DataFrame(schema={"gsis_id": pl.String})
    assert await ingest.replace_player_background(db, empty) == 0
    assert await db.scalar(select(func.count()).select_from(PlayerBackground)) == 1


async def test_crosswalk_moves_an_id_without_tripping_uniqueness(db: AsyncSession) -> None:
    """If nflverse fixes a mapping, the gsis id moves to the right Sleeper player."""
    db.add_all(
        [
            Player(sleeper_id="1", name="Wrongly linked", position="WR", gsis_id="00-9"),
            Player(sleeper_id="2", name="Right player", position="WR"),
        ]
    )
    await db.commit()
    changed = await ingest.apply_crosswalk(
        db, pl.DataFrame({"gsis_id": ["00-9"], "sleeper_id": ["2"]})
    )
    await db.commit()
    assert changed == 1
    links = dict((await db.execute(select(Player.sleeper_id, Player.gsis_id))).all())
    assert links == {"1": None, "2": "00-9"}


def _everyone(rows: list[tuple[str, str, str, str, str | None]]) -> pl.DataFrame:
    return pl.DataFrame(
        rows, schema=["gsis_id", "name", "position", "team", "espn_id"], orient="row"
    )


async def test_rookies_link_from_the_player_list(db: AsyncSession) -> None:
    """M-13: ESPN id first, else one exact name + position + team fit; never a guess."""
    db.add_all(
        [
            Player(sleeper_id="1", name="Drew Stevens", position="K", nfl_team="WAS",
                   espn_id="5081335"),
            Player(sleeper_id="2", name="Trey Smack", position="K", nfl_team="GB"),
            Player(sleeper_id="3", name="Sam Twin", position="WR", nfl_team="LA"),
            Player(sleeper_id="4", name="Linked Already", position="WR", gsis_id="00-9"),
            Player(sleeper_id="5", name="Wants Taken", position="WR", nfl_team="NE"),
        ]
    )  # fmt: skip
    await db.commit()
    everyone = _everyone(
        [
            ("00-1", "Drew Stevens (renamed)", "K", "WAS", "5081335"),  # by ESPN id
            ("00-2", "Trey Smack", "K", "GB", "4869461"),  # by name; ESPN id filled
            ("00-3", "Sam Twin", "WR", "LA", None),
            ("00-4", "Sam Twin", "WR", "LA", None),  # two fit: no link
            ("00-9", "Wants Taken", "WR", "NE", None),  # id already held by another player
        ]
    )
    assert await ingest.link_from_player_list(db, everyone) == 2
    await db.commit()
    rows = {
        r.sleeper_id: (r.gsis_id, r.espn_id)
        for r in await db.scalars(select(Player).order_by(Player.id))
    }
    assert rows == {
        "1": ("00-1", "5081335"),
        "2": ("00-2", "4869461"),
        "3": (None, None),
        "4": ("00-9", None),
        "5": (None, None),
    }
    assert await ingest.link_from_player_list(db, everyone) == 0  # nothing left to do
