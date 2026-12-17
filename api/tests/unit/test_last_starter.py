"""The last starter league-wide at each position (ADR-077, P4 step 13d)."""

from app.model.value import last_starter_levels


def ranks(n: int, top: float) -> list[float]:
    return [top - i for i in range(n)]  # top, top-1, ...


def test_dedicated_slots_set_the_level_without_a_flex() -> None:
    levels = last_starter_levels(
        ["QB", "WR", "WR", "BN"], 2, {"QB": ranks(5, 20), "WR": ranks(8, 15)}
    )
    assert levels == {"QB": 19.0, "WR": 12.0}  # 2nd QB; 4th WR


def test_the_flex_goes_to_the_best_eligible_player_left() -> None:
    # 2 teams, one RB, one WR, one FLEX each: after RB 10, 9 and WR 8, 7, the flex picks take
    # the best left: RB 8, then RB 7 over WR 6
    values = {"RB": [10, 9, 8, 7, 1], "WR": [8, 7, 6, 5]}
    levels = last_starter_levels(["RB", "WR", "FLEX"], 2, values)
    assert levels == {"RB": 7, "WR": 7}


def test_narrow_flex_slots_fill_before_wide_ones() -> None:
    # REC_FLEX first takes the TE, so SUPER_FLEX gets the QB; the other way round the TE would
    # go to SUPER_FLEX and REC_FLEX would be left with a 1-point receiver
    values = {"QB": [9.0], "TE": [10.0], "WR": [1.0]}
    levels = last_starter_levels(["SUPER_FLEX", "REC_FLEX"], 1, values)
    assert levels == {"TE": 10.0, "QB": 9.0}


def test_too_few_projected_players_means_a_level_of_zero() -> None:
    assert last_starter_levels(["K"], 3, {"K": [8.0, 7.0]}) == {"K": 0.0}


def test_a_position_that_never_starts_has_no_level() -> None:
    levels = last_starter_levels(["QB"], 2, {"QB": [20.0, 18.0], "K": [9.0]})
    assert "K" not in levels
