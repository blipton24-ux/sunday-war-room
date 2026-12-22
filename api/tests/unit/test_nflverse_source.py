"""The nflverse source module: contracts fail loudly, data comes out clean and canonical."""

from datetime import UTC, datetime

import nflreadpy
import polars as pl
import pytest

from app.sources import nflverse
from tests import nflverse_fakes as fake


def test_missing_stat_column_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    df = fake.player_stats(
        [{"gsis_id": "00-1", "position": "WR", "season": 2026, "week": 1, "team": "KC"}]
    ).drop("receiving_yards")
    monkeypatch.setattr(nflreadpy, "load_player_stats", lambda seasons: df)
    with pytest.raises(nflverse.NflverseSchemaError, match="receiving_yards"):
        nflverse.load_player_stats([2026])


def test_missing_season_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never quietly train on fewer seasons than asked for."""
    df = fake.player_stats(
        [{"gsis_id": "00-1", "position": "WR", "season": 2025, "week": 1, "team": "KC"}]
    )
    monkeypatch.setattr(nflreadpy, "load_player_stats", lambda seasons: df)
    with pytest.raises(nflverse.NflverseSchemaError, match=r"\[2026\]"):
        nflverse.load_player_stats([2025, 2026])


def test_player_stats_keep_regular_season_fantasy_players(monkeypatch: pytest.MonkeyPatch) -> None:
    df = fake.player_stats(
        [
            {"gsis_id": "00-1", "position": "WR", "season": 2026, "week": 1, "team": "LA",
             "opponent_team": "LAR", "receiving_yards": 88.0},
            {"gsis_id": "00-2", "position": "CB", "season": 2026, "week": 1, "team": "KC"},
            {"gsis_id": "00-3", "position": "QB", "season": 2026, "week": 19, "team": "KC",
             "season_type": "POST"},
            {"gsis_id": None, "position": "RB", "season": 2026, "week": 1, "team": "KC"},
        ]
    )  # fmt: skip
    monkeypatch.setattr(nflreadpy, "load_player_stats", lambda seasons: df)
    out = nflverse.load_player_stats([2026])
    assert out["gsis_id"].to_list() == ["00-1"]
    assert out["team"].to_list() == ["LA"] and out["opponent"].to_list() == ["LA"]
    assert out["receiving_yards"].to_list() == [88.0]


def test_fullbacks_and_two_way_players_keep_their_offense(monkeypatch: pytest.MonkeyPatch) -> None:
    """M-44: nflverse lists Travis Hunter at cornerback; in fantasy he is a receiver."""
    df = fake.player_stats(
        [
            {"gsis_id": "00-FB", "position": "FB", "season": 2026, "week": 1, "team": "SF"},
            {"gsis_id": "00-2W", "position": "CB", "season": 2026, "week": 1, "team": "JAX",
             "targets": 4.0},
            {"gsis_id": "00-CB", "position": "CB", "season": 2026, "week": 1, "team": "KC"},
        ]
    )  # fmt: skip
    monkeypatch.setattr(nflreadpy, "load_player_stats", lambda seasons: df)
    assert nflverse.load_player_stats([2026])["gsis_id"].to_list() == ["00-FB", "00-2W"]


def test_schedule_kickoff_is_utc(monkeypatch: pytest.MonkeyPatch) -> None:
    df = fake.schedules(
        [{"game_id": "2026_01_KC_LAR", "season": 2026, "week": 1, "home_team": "LAR",
          "away_team": "KC", "home_score": None, "away_score": None,
          "gameday": "2026-09-13", "gametime": "16:25"}]
    )  # fmt: skip
    monkeypatch.setattr(nflreadpy, "load_schedules", lambda seasons: df)
    out = nflverse.load_schedule([2026]).row(0, named=True)
    assert out["home"] == "LA"
    # 4:25 PM Eastern (daylight time) = 20:25 UTC
    assert out["kickoff_at"] == datetime(2026, 9, 13, 20, 25, tzinfo=UTC)


def test_defense_rows_get_points_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    sched = pl.DataFrame(
        {"season": [2026], "week": [1], "home": ["LA"], "away": ["KC"],
         "home_score": [24], "away_score": [17]}
    )  # fmt: skip
    ts = fake.team_stats(
        [{"team": "LA", "opponent_team": "KC", "season": 2026, "week": 1, "def_sacks": 3.0},
         {"team": "KC", "opponent_team": "LA", "season": 2026, "week": 1}]
    )  # fmt: skip
    monkeypatch.setattr(nflreadpy, "load_team_stats", lambda seasons: ts)
    out = {r["gsis_id"]: r for r in nflverse.load_defense_stats([2026], sched).to_dicts()}
    assert out["TEAM_LA"]["points_allowed"] == 17.0 and out["TEAM_LA"]["def_sacks"] == 3.0
    assert out["TEAM_KC"]["points_allowed"] == 24.0
    assert out["TEAM_KC"]["position"] == "DEF"


def test_crosswalk_drops_ambiguous_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    ids = fake.ff_playerids(
        [
            {"gsis_id": "00-1", "sleeper_id": 100},
            {"gsis_id": "00-2", "sleeper_id": 200},
            {"gsis_id": "00-3", "sleeper_id": 200},  # sleeper 200 maps to two players
            {"gsis_id": None, "sleeper_id": 300},
        ]
    )
    monkeypatch.setattr(nflreadpy, "load_ff_playerids", lambda: ids)
    out = nflverse.load_id_crosswalk()
    assert out.select("gsis_id", "sleeper_id").rows() == [("00-1", "100")]


def test_play_usage_counts_red_zone_and_goal_line_chances(monkeypatch: pytest.MonkeyPatch) -> None:
    def play(**kw: object) -> dict[str, object]:
        base = {
            "season": 2025,
            "season_type": "REG",
            "week": 3,
            "game_id": "g1",
            "posteam": "LA",
            "fixed_drive": 1,
            "play_type": "pass",
            "yardline_100": 50,
            "two_point_attempt": 0,
            "rusher_player_id": None,
            "receiver_player_id": None,
            "air_yards": None,
            "defteam": "SF",
            "yards_gained": 0,
            "extra_point_attempt": 0,
            "safety": 0,
            "defensive_two_point_conv": 0,
            "defensive_extra_point_conv": 0,
            "home_team": "SF",
            "away_team": "LA",
            "touchdown": 0,
            "td_team": None,
            "interception": 0,
            "punt_blocked": 0,
            "field_goal_result": None,
        }
        return {**base, **kw}

    plays = pl.DataFrame([
        play(receiver_player_id="puka", yardline_100=18, air_yards=20),  # red zone, end zone
        play(receiver_player_id="puka", yardline_100=15, air_yards=5),  # red zone only
        play(receiver_player_id="puka", yardline_100=40, air_yards=45),  # end zone from the 40
        play(receiver_player_id="puka", yardline_100=8, play_type="no_play"),  # wiped out
        play(play_type="run", rusher_player_id="kyren", yardline_100=4, fixed_drive=2),
        play(play_type="run", rusher_player_id="kyren", yardline_100=9, fixed_drive=2),
        play(play_type="run", rusher_player_id="kyren", yardline_100=2, two_point_attempt=1),
        play(play_type="run", rusher_player_id="kyren", yardline_100=3, season_type="POST"),
    ])  # fmt: skip
    monkeypatch.setattr(nflreadpy, "load_pbp", lambda seasons: plays)
    players, teams, _ = nflverse.load_play_usage([2025])
    by = {r["gsis_id"]: r for r in players.to_dicts()}
    assert {k: by["puka"][k] for k in ("rz_targets", "ez_targets", "rz_carries")} == {
        "rz_targets": 2,
        "ez_targets": 2,
        "rz_carries": 0,
    }
    assert {k: by["kyren"][k] for k in ("rz_carries", "carries_in10", "carries_in5")} == {
        "rz_carries": 2,
        "carries_in10": 2,
        "carries_in5": 1,
    }
    # drives 1 and 2 both reached the red zone
    assert teams.to_dicts() == [{"team": "LA", "season": 2025, "week": 3, "rz_drives": 2}]


def test_play_usage_needs_its_columns_and_season(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nflreadpy, "load_pbp", lambda seasons: pl.DataFrame({"season": [2025]}))
    with pytest.raises(nflverse.NflverseSchemaError):
        nflverse.load_play_usage([2025])


def test_defense_counts_yards_allowed_two_point_returns_and_one_point_safeties() -> None:
    def play(**kw: object) -> dict[str, object]:
        base = {"season": 2025, "season_type": "REG", "week": 3, "defteam": "SF",
                "play_type": "run", "yards_gained": 0, "two_point_attempt": 0,
                "extra_point_attempt": 0, "safety": 0, "defensive_two_point_conv": 0,
                "defensive_extra_point_conv": 0, "game_id": "g", "home_team": "SF",
                "away_team": "LA", "posteam": "LA", "touchdown": 0, "td_team": None,
                "interception": 0, "punt_blocked": 0, "field_goal_result": None}  # fmt: skip
        return {**base, **kw}

    plays = pl.DataFrame([
        play(yards_gained=12),
        play(play_type="pass", yards_gained=30),
        play(play_type="pass", yards_gained=-8),  # a sack counts at its loss
        play(play_type="qb_kneel", yards_gained=-1),
        play(play_type="no_play", yards_gained=15),  # wiped out by a penalty
        play(play_type="pass", yards_gained=2, two_point_attempt=1,
             defensive_two_point_conv=1),  # try returned: 2 points, yards not counted
        play(play_type="extra_point", extra_point_attempt=1, safety=1),  # one-point safety
        play(play_type="punt", yards_gained=40),  # not a scrimmage play for the offense
        play(defteam="LA", yards_gained=5),
        play(yards_gained=99, season_type="POST"),
    ])  # fmt: skip
    out = {r["team"]: r for r in nflverse.defense_counts(plays).to_dicts()}
    assert out["SF"]["yards_allowed"] == 12 + 30 - 8 - 1
    assert out["SF"]["two_pt_returns"] == 1 and out["SF"]["one_pt_safeties"] == 1
    assert out["LA"]["yards_allowed"] == 5 and out["LA"]["two_pt_returns"] == 0


def _td_play(**kw: object) -> dict[str, object]:
    base = {"season": 2026, "season_type": "REG", "week": 2, "game_id": "g", "home_team": "NE",
            "away_team": "PIT", "posteam": "PIT", "defteam": "NE", "play_type": "pass",
            "yards_gained": 0, "two_point_attempt": 0, "extra_point_attempt": 0, "safety": 0,
            "defensive_two_point_conv": 0, "defensive_extra_point_conv": 0, "touchdown": 1,
            "td_team": "NE", "interception": 0, "punt_blocked": 0,
            "field_goal_result": None}  # fmt: skip
    return {**base, **kw}


def test_return_touchdowns_by_kind() -> None:
    """ADR-093 (M-40). On a kickoff nflverse lists the receiving team as having the ball."""
    plays = pl.DataFrame([
        _td_play(),  # a strip-sack returned: a fumble return
        _td_play(interception=1),
        _td_play(play_type="kickoff", posteam="NE", defteam="PIT"),  # returned for a TD
        _td_play(play_type="kickoff", posteam="PIT", defteam="NE"),  # kicking team recovers
        _td_play(play_type="punt"),  # punt returned
        _td_play(play_type="punt", punt_blocked=1),
        _td_play(play_type="field_goal", field_goal_result="blocked"),
        _td_play(td_team="PIT"),  # the offense's own touchdown: not a return
        _td_play(play_type="punt", td_team="PIT", posteam="PIT"),  # a muff the kickers recover
    ])  # fmt: skip
    kinds = nflverse.return_touchdowns(plays)
    ne = sorted(kinds.filter(pl.col("team") == "NE")["kind"].to_list())
    assert ne == ["blk_kick_tds", "blk_kick_tds", "fum_ret_tds", "fum_ret_tds", "int_tds",
                  "kr_tds", "pr_tds"]  # fmt: skip
    assert kinds.filter(pl.col("team") == "PIT")["kind"].to_list() == ["fum_ret_tds"]
    assert set(kinds["opponent"]) == {"PIT", "NE"}


def test_defense_counts_touchdowns_and_what_the_opponents_defense_scored() -> None:
    plays = pl.DataFrame([
        _td_play(),  # NE: a fumble returned for a touchdown against PIT's offense
        _td_play(posteam="NE", defteam="PIT", td_team="PIT", interception=1),  # pick-six vs NE
        _td_play(play_type="punt", posteam="NE", defteam="PIT", td_team="PIT"),  # vs NE's punt team
        _td_play(posteam="NE", defteam="PIT", touchdown=0, td_team=None, safety=1),  # vs NE
    ])  # fmt: skip
    out = {r["team"]: r for r in nflverse.defense_counts(plays).to_dicts()}
    assert out["NE"]["fum_ret_tds"] == 1 and out["NE"]["pbp_counts"] == 1
    # only the pick-six and the safety came against NE's offense; the punt return counts as allowed
    assert out["NE"]["opp_def_tds"] == 1 and out["NE"]["opp_safeties"] == 1
    assert out["PIT"]["int_tds"] == 1 and out["PIT"]["pr_tds"] == 1
    assert out["PIT"]["opp_def_tds"] == 1 and out["PIT"]["opp_safeties"] == 0
