"""Kicker and defense inputs (P4 step 12b): hand-checked values on a tiny made-up league, and the
leak test (everything from the projected week on changes; no row may move)."""

import numpy as np
import pandas as pd
import pytest

from app.model.ml.data import ModelData
from app.model.ml.features import TARGET_COLUMNS
from app.model.ml.team_features import build_team_features
from tests.unit.test_ml_features import SEASONS, WEEKS, league, scrambled_from, stat


def with_kickers_and_defenses(data: ModelData) -> ModelData:
    """k1 kicks for AAA: one 0-39 try a week (made), a 40-49 try in even weeks (missed), 3
    extra points (2 made). AAA's defense: 2 sacks and 1 interception a week, allows 300 yards and
    20 points; BBB's defense allows 400 yards and 24 points."""
    rows = []
    for season in SEASONS:
        for week in WEEKS:
            even = week % 2 == 0
            rows += [
                stat("k1", "K", "AAA", season, week, fg_made_30_39=1.0,
                     fg_missed_40_49=1.0 if even else 0.0, pat_att=3.0, pat_made=2.0),
                stat("TEAM_AAA", "DEF", "AAA", season, week, def_sacks=2.0,
                     def_interceptions=1.0, points_allowed=20.0, yards_allowed=300.0),
                stat("TEAM_BBB", "DEF", "BBB", season, week, def_sacks=1.0,
                     points_allowed=24.0, yards_allowed=400.0),
            ]  # fmt: skip
    stats = pd.concat([data.stats, pd.DataFrame(rows)], ignore_index=True)
    return ModelData(stats, data.games, data.injuries, data.depth, data.background)


def data() -> ModelData:
    return with_kickers_and_defenses(league())


def targets(d: ModelData, season: int, week: int) -> pd.DataFrame:
    s = d.stats
    at = (s["season"] == season) & (s["week"] == week) & s["position"].isin(["K", "DEF"])
    return s[at][list(TARGET_COLUMNS)]


def row(table: pd.DataFrame, gid: str) -> pd.Series:
    return table[table["gsis_id"] == gid].iloc[0]


@pytest.mark.parametrize(("season", "week"), [(2025, 1), (2025, 4), (2025, 6), (2024, 2)])
def test_nothing_from_the_projected_week_on_moves_a_row(season: int, week: int) -> None:
    d = data()
    tg = targets(d, season, week)
    before = build_team_features(d, tg)
    after = build_team_features(scrambled_from(d, season, week), tg)
    pd.testing.assert_frame_equal(before, after)


def test_kicker_tries_make_rates_and_the_teams_kicking() -> None:
    d = data()
    k = row(build_team_features(d, targets(d, 2025, 5)), "k1")
    # weeks 1-4 of 2025: four 0-39 tries all made; 40-49 tries in weeks 2 and 4, both missed
    assert k["k_fga_0_39_pg_season"] == 1.0 and k["k_make_0_39_season"] == 1.0
    assert k["k_fga_40_49_pg_season"] == 0.5 and k["k_make_40_49_season"] == 0.0
    assert np.isnan(k["k_make_50p_season"])  # no 50+ tries: unknown, not 0%
    assert k["k_pat_pg_recent"] == 3.0 and k["k_pat_make_recent"] == pytest.approx(2 / 3)
    assert k["team_fga_0_39_pg_recent"] == 1.0
    assert k["implied_team"] == pytest.approx(23.5)  # AAA at home in week 5, 3-point favourite
    assert np.isnan(k["def_sacks_pg_season"])  # defense inputs are empty on a kicker row


def test_defense_inputs_and_the_opponents_offense() -> None:
    d = data()
    t = build_team_features(d, targets(d, 2025, 3))
    aaa, bbb = row(t, "TEAM_AAA"), row(t, "TEAM_BBB")
    assert aaa["def_sacks_pg_season"] == 2.0 and aaa["def_takeaways_pg_season"] == 1.0
    assert aaa["def_yards_allowed_pg_recent"] == 300.0
    # AAA faces BBB's offense, which AAA's defense held to 300 yards and 20 points a game
    assert aaa["opp_off_yards_pg_season"] == 300.0 and aaa["opp_off_points_pg_season"] == 20.0
    assert aaa["opp_off_sacked_pg_recent"] == 2.0 and aaa["opp_off_giveaways_pg_recent"] == 1.0
    assert bbb["opp_off_yards_pg_season"] == 400.0
    assert np.isnan(aaa["k_fga_0_39_pg_season"])


def test_week_one_has_no_season_values_and_recent_reaches_back_a_season() -> None:
    d = data()
    t = build_team_features(d, targets(d, 2025, 1))
    k, aaa = row(t, "k1"), row(t, "TEAM_AAA")
    assert np.isnan(k["k_fga_0_39_pg_season"]) and k["k_fga_0_39_pg_recent"] == 1.0
    assert np.isnan(aaa["def_sacks_pg_season"]) and aaa["def_sacks_pg_recent"] == 2.0


def test_only_kicker_and_defense_rows_are_taken() -> None:
    d = data()
    s = d.stats
    wr = s[(s["gsis_id"] == "wr1") & (s["season"] == 2025) & (s["week"] == 3)]
    with pytest.raises(ValueError, match="K and DEF rows only"):
        build_team_features(d, wr[list(TARGET_COLUMNS)])
