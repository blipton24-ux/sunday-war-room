"""Home's rules (P6, ADR-118 to ADR-122): pure functions, no database."""

from datetime import UTC, datetime, timedelta

from app.services.home import (
    BenchedOption,
    StarterResult,
    best_call,
    due_today,
    is_recap_day,
    lineup_slots_best,
    standing_place,
    strength_rank,
    worth_showing,
)

# 2026-12-13 is a Sunday; times are UTC (Eastern is UTC-5 in December).
SUN_11AM_ET = datetime(2026, 12, 13, 16, 0, tzinfo=UTC)


def test_recap_days_are_monday_and_tuesday_eastern() -> None:
    assert not is_recap_day(SUN_11AM_ET)
    assert is_recap_day(SUN_11AM_ET + timedelta(days=1))  # Monday
    assert is_recap_day(SUN_11AM_ET + timedelta(days=2))  # Tuesday
    assert not is_recap_day(SUN_11AM_ET + timedelta(days=3))  # Wednesday
    # Monday 1 am Eastern is still Monday, even though it is already 6 am UTC.
    assert is_recap_day(datetime(2026, 12, 14, 6, 0, tzinfo=UTC))
    # Sunday 11 pm Eastern is Monday 4 am UTC: still Sunday for the manager.
    assert not is_recap_day(datetime(2026, 12, 14, 4, 0, tzinfo=UTC))


def test_due_today_means_later_today_in_eastern_time() -> None:
    one_pm = SUN_11AM_ET + timedelta(hours=2)
    assert due_today([one_pm], SUN_11AM_ET)
    assert due_today([None, one_pm], SUN_11AM_ET)
    assert not due_today([SUN_11AM_ET - timedelta(minutes=1)], SUN_11AM_ET)  # already passed
    assert not due_today([SUN_11AM_ET + timedelta(days=1)], SUN_11AM_ET)  # Monday night
    assert not due_today([], SUN_11AM_ET)
    # Sunday 8:20 pm Eastern is Monday 1:20 am UTC: still today.
    assert due_today([datetime(2026, 12, 14, 1, 20, tzinfo=UTC)], SUN_11AM_ET)


def test_lineup_slots_best_counts_slots_without_a_swap() -> None:
    assert lineup_slots_best(starting_slots=9, swaps=2) == 7
    assert lineup_slots_best(starting_slots=9, swaps=0) == 9
    assert lineup_slots_best(starting_slots=9, swaps=12) == 0


def test_standing_place_by_wins_then_points_for() -> None:
    teams = {1: (6, 3, 0, 1100.0), 2: (6, 3, 0, 1200.0), 3: (7, 2, 0, 900.0), 4: (2, 7, 0, 800.0)}
    assert standing_place(3, teams) == 1
    assert standing_place(2, teams) == 2  # ties on record broken by points for
    assert standing_place(1, teams) == 3
    assert standing_place(4, teams) == 4
    # a tie counts as half a win
    assert standing_place(5, {5: (5, 3, 1, 0.0), 6: (5, 4, 0, 999.0)}) == 1


def test_strength_rank_orders_by_best_lineup_per_week() -> None:
    per_week = {1: 120.0, 2: 131.5, 3: 98.0}
    assert strength_rank(2, per_week) == 1
    assert strength_rank(1, per_week) == 2
    assert strength_rank(3, per_week) == 3
    assert strength_rank(9, per_week) is None  # team not ranked (no projections)


def test_worth_showing_needs_one_point_a_week() -> None:
    assert worth_showing(1.0) and worth_showing(9.3)
    assert not worth_showing(0.99) and not worth_showing(-2.0) and not worth_showing(None)


def S(pid: int, slot: str, pos: str, proj: float, actual: float) -> StarterResult:
    return StarterResult(pid, slot, pos, proj, actual)


def B(pid: int, pos: str, proj: float, actual: float) -> BenchedOption:
    return BenchedOption(pid, pos, proj, actual)


def test_best_call_is_the_start_that_beat_its_best_alternative_most() -> None:
    starters = [
        S(1, "WR", "WR", 14.0, 30.0),
        S(2, "RB", "RB", 12.0, 8.0),
        S(3, "FLEX", "TE", 9.0, 15.0),
    ]
    bench = [B(10, "WR", 11.0, 8.0), B(11, "RB", 10.0, 20.0), B(12, "TE", 8.0, 2.0)]
    call = best_call(starters, bench)
    assert call is not None
    # WR1 over the best benched WR (10, proj 11, scored 8): +22. FLEX TE over the best benched
    # FLEX option by projection (WR 10, proj 11 > RB 10 > TE 8), scored 8: +7. RB lost (-12).
    assert (call.started, call.over, call.gain) == (1, 10, 22.0)


def test_best_call_ignores_slots_without_an_alternative_and_losing_calls() -> None:
    assert best_call([S(1, "QB", "QB", 20.0, 25.0)], [B(10, "RB", 9.0, 3.0)]) is None
    assert best_call([S(1, "RB", "RB", 12.0, 5.0)], [B(10, "RB", 10.0, 9.0)]) is None
    assert best_call([], []) is None


def test_best_call_counts_only_close_calls() -> None:
    # ADR-122 (amended): an obvious start (20 projected over 5) is not a call, however big the gap.
    assert best_call([S(1, "QB", "QB", 20.0, 40.0)], [B(10, "QB", 5.0, 3.0)]) is None
    # Bench projected within 3 points, or higher: a real choice that paid off.
    call = best_call(
        [S(1, "WR", "WR", 11.0, 20.0), S(2, "RB", "RB", 9.0, 14.0)],
        [B(10, "WR", 8.5, 4.0), B(11, "RB", 12.0, 6.0)],
    )
    assert call is not None and (call.started, call.over, call.gain) == (1, 10, 16.0)
