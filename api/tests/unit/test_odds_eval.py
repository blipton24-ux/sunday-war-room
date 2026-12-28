"""The playoff-odds replay's own logic (P5 step 4), on cases worked out by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.adapters.base import SeasonRules
from app.model.odds_eval import (
    bootstrap_difference,
    brier,
    coin_flip_odds,
    player_pool,
    reliability,
    round_robin,
    season_outcome,
    snake_draft,
    started_points,
    weekly_moves,
)


def test_the_pool_only_uses_what_was_known_that_week() -> None:
    stats = pd.DataFrame(
        [
            ("stayed", 2024, 3, "RB", "AAA"),
            ("stayed", 2024, 9, "RB", "BBB"),  # traded later: not yet known in week 5
            ("last_year", 2023, 17, "WR", "CCC"),
            ("rookie", 2024, 8, "TE", "DDD"),  # first game later: on a team all along
            ("gone", 2022, 1, "QB", "EEE"),
        ],
        columns=["gsis_id", "season", "week", "position", "team"],
    )
    pool = player_pool(stats, 2024, 5).set_index("gsis_id")
    assert pool["team"].to_dict() == {"stayed": "AAA", "last_year": "CCC", "rookie": "DDD"}


def test_the_draft_takes_turns_and_respects_the_position_limits() -> None:
    players = pd.DataFrame(
        {"gsis_id": [f"q{i}" for i in range(4)] + [f"r{i}" for i in range(4)],
         "position": ["QB"] * 4 + ["RB"] * 4,
         "value": [100.0, 90, 80, 70, 50, 40, 30, 20]}
    )  # fmt: skip
    rosters = snake_draft(players, 2, {"QB": 1, "RB": 2}, np.random.default_rng(0), noise=0.0)
    assert rosters == [["q0", "r1", "r2"], ["r0", "q1", "r3"]]


def test_every_team_plays_once_a_week() -> None:
    games = round_robin([1, 2, 3, 4], range(1, 7), np.random.default_rng(0))
    for week in range(1, 7):
        playing = [t for w, h, a in games if w == week for t in (h, a) if t is not None]
        assert sorted(playing) == [1, 2, 3, 4]


def test_a_lineup_is_picked_on_projections_and_scored_on_what_happened() -> None:
    positions = {"a": "QB", "b": "QB", "c": "QB"}
    projected = {"a": 20.0, "b": 18.0, "c": 5.0}
    actual = {"b": 3.0, "c": 30.0}  # a did not play
    assert started_points(["QB", "BN"], ["a", "b", "c"], positions, projected, actual) == 3.0


def test_a_move_swaps_the_weakest_player_for_a_clearly_better_free_one() -> None:
    positions = {"a": "RB", "b": "RB", "free": "RB", "kicker": "K"}
    value = {"a": 100.0, "b": 20.0, "free": 60.0, "kicker": 500.0}
    assert weekly_moves([["a", "b"]], positions, value, [0]) == [["a", "free"]]
    assert weekly_moves([["a", "b"]], positions, value | {"free": 22.0}, [0]) == [["a", "b"]]


def test_the_real_outcome_goes_through_the_same_standings_and_bracket() -> None:
    scores = {1: {1: 10.0, 2: 1.0, 3: 2.0}, 2: {1: 9.0, 2: 3.0, 3: 50.0},
              3: {1: 8.0, 2: 99.0, 3: 99.0}, 4: {1: 1.0, 2: 99.0, 3: 99.0}}  # fmt: skip
    rules = SeasonRules(playoff_week_start=3, playoff_teams=2)
    made, champion = season_outcome(scores, [(1, 1, 4), (1, 2, 3), (2, 1, 2), (2, 3, 4)], rules)
    # team 2 won twice and team 1 once; 3 and 4 only tied each other
    assert made == {1, 2}
    assert champion in made


def test_coin_flips_give_equal_teams_equal_chances() -> None:
    schedule = [(1, 1, 2), (1, 3, 4)]
    rules = SeasonRules(playoff_week_start=2, playoff_teams=2)
    record = {t: (0.0, 0.0, None) for t in (1, 2, 3, 4)}
    odds = coin_flip_odds(record, schedule, rules, 1, runs=4000, seed=1)
    for playoffs, title in odds.values():
        assert playoffs == pytest.approx(0.5, abs=0.03)
        assert title == pytest.approx(0.25, abs=0.03)


def test_brier_and_the_reliability_bands() -> None:
    p, y = np.array([0.0, 0.62, 0.68, 1.0]), np.array([0, 1, 0, 1])
    assert brier(p, y) == pytest.approx((0 + 0.38**2 + 0.68**2 + 0) / 4)
    table = reliability(p, y, np.array([1, 1, 2, 2]))
    row = table.set_index("band").loc[6]
    assert (row["rows"], row["leagues"], row["said"], row["happened"]) == (2, 2, 0.65, 0.5)
    assert table.set_index("band").loc[9, "rows"] == 1  # 100% belongs to the top band


def test_the_interval_resamples_whole_leagues() -> None:
    y = np.array([1, 1, 1, 1])
    good, bad = np.array([0.9, 0.9, 0.9, 0.9]), np.array([0.5, 0.5, 0.5, 0.5])
    change, low, high = bootstrap_difference(good, bad, y, np.array([1, 1, 2, 2]))
    assert change == pytest.approx(0.01 - 0.25)
    assert low == pytest.approx(change) and high == pytest.approx(change)
