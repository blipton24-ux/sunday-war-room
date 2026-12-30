"""Injury rates measured from snap counts and injury reports (P5 step 3, ADR-174)."""

from __future__ import annotations

import pandas as pd
import pytest

from app.model.injury_rates import load_injury_rates, measure_injury_rates, rates_json
from app.model.season_sim import InjuryRate


def games(weeks: int = 8, season: int = 2020) -> pd.DataFrame:
    return pd.DataFrame(
        [{"season": season, "week": w, "home": "AAA", "away": "BBB"} for w in range(1, weeks + 1)]
    )


def snaps(player: str, weeks: list[int], share: float = 0.9) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"gsis_id": player, "season": 2020, "week": w, "position": "RB", "team": "AAA",
             "snap": share}
            for w in weeks
        ]
    )  # fmt: skip


def reports(rows: list[tuple[str, int, str | None, str | None]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"gsis_id": p, "season": 2020, "week": w, "report_status": s, "roster_status": r}
            for p, w, s, r in rows
        ],
        columns=["gsis_id", "season", "week", "report_status", "roster_status"],
    )


def test_an_injury_absence_is_counted_from_the_first_missed_game_to_the_return() -> None:
    # A plays weeks 1-3, is out 4 and 5 (listed only for 4), then plays 6-8
    rate = measure_injury_rates(
        snaps("a", [1, 2, 3, 6, 7, 8]), reports([("a", 4, "Out", None)]), games()
    )["RB"]
    # at risk from week 3, once established, in every game he could have played: 3, 4, 6, 7
    # and 8, the games right after coming back included; hurt once, in week 4
    assert rate.onset == pytest.approx(1 / 5)
    assert rate.lengths[:2] == (0.0, 1.0)
    assert rate.never_back == 0.0


def test_a_healthy_benching_is_not_an_injury() -> None:
    rate = measure_injury_rates(snaps("a", [1, 2, 3, 6, 7, 8]), reports([]), games())["RB"]
    assert rate.onset == 0.0


def test_a_reserve_list_placement_is_an_injury_and_the_season_ending_is_not_a_return() -> None:
    rate = measure_injury_rates(
        snaps("a", [1, 2]), reports([("a", 3, None, "RES")]), games()
    )["RB"]  # fmt: skip
    assert rate.onset == 1.0
    assert rate.never_back == 1.0
    assert sum(rate.lengths) == 0.0


def test_a_part_time_player_is_not_a_regular() -> None:
    both = pd.concat([snaps("a", [1, 2, 3]), snaps("b", [1, 2], share=0.1)])
    rate = measure_injury_rates(both, reports([("b", 3, "Out", None)]), games(weeks=3))["RB"]
    assert rate.onset == 0.0


def test_an_absence_cut_short_by_the_season_still_counts_as_longer_than_it_was_seen() -> None:
    # a: hurt for 1 game and back. b: hurt in the last game, so only known to be at least 1.
    both = pd.concat([snaps("a", [1, 2, 4, 5]), snaps("b", [1, 2, 3, 4])])
    listed = reports([("a", 3, "Out", None), ("b", 5, "Out", None)])
    rate = measure_injury_rates(both, listed, games(weeks=5))["RB"]
    assert rate.lengths[0] == pytest.approx(0.5)  # of the two, one is known to have come back
    assert rate.never_back == pytest.approx(0.5)


def test_the_committed_rates_load_for_the_positions_that_get_hurt() -> None:
    rates = load_injury_rates()
    assert set(rates) == {"QB", "RB", "WR", "TE"}
    for rate in rates.values():
        assert isinstance(rate, InjuryRate)
        assert 0.0 < rate.onset < 0.2
        assert sum(rate.lengths) + rate.never_back == pytest.approx(1.0, abs=1e-3)


def test_rates_survive_being_written() -> None:
    rates = {"RB": InjuryRate(0.05, (0.5, 0.25), 0.25)}
    text = rates_json(rates, "made up")
    assert '"onset": 0.05' in text and '"fitted_on": "made up"' in text
