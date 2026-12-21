"""Which lineup calls count (ADR-156), and the projections against a simple guess (ADR-157)."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from app.model.lineup import LineupPlayer
from app.model.lineup_calls import LineupCall, replayed_calls, saved_calls
from app.services.accuracy import against_guess

THU = datetime(2026, 12, 24, 20, tzinfo=UTC)
SUN = datetime(2026, 12, 27, 18, tzinfo=UTC)
WED = THU - timedelta(days=1)
SAT = SUN - timedelta(days=1)
STARTER, STAR, OTHER, FLEX_MAN = 1, 2, 3, 4
KICKOFFS = {STARTER: SUN, STAR: SUN, OTHER: SUN, FLEX_MAN: SUN}


@dataclass(frozen=True)
class Look:
    taken_at: datetime
    starters: list[dict[str, Any]]
    calls: list[dict[str, Any]]


def look(at: datetime, starters: dict[int, str], *calls: tuple[str, int, int | None]) -> Look:
    return Look(
        at,
        [{"player_id": p, "slot": s} for p, s in starters.items()],
        [{"slot": s, "in": i, "out": o, "gain": 3.0} for s, i, o in calls],
    )


BEFORE = {STARTER: "WR", FLEX_MAN: "FLEX"}
CALL = ("WR", STAR, STARTER)


def test_a_call_left_alone_counts_as_skipped() -> None:
    assert saved_calls([look(WED, BEFORE, CALL)], BEFORE, KICKOFFS) == [
        LineupCall("WR", STAR, STARTER, made=False)
    ]


def test_a_call_the_manager_made_counts_as_made() -> None:
    after = {STAR: "WR", FLEX_MAN: "FLEX"}
    assert saved_calls([look(WED, BEFORE, CALL), look(SAT, after)], after, KICKOFFS) == [
        LineupCall("WR", STAR, STARTER, made=True)
    ]


def test_a_call_that_went_away_on_its_own_was_taken_back() -> None:
    assert saved_calls([look(WED, BEFORE, CALL), look(SAT, BEFORE)], BEFORE, KICKOFFS) == []


def test_a_starter_benched_for_someone_else_is_not_a_skipped_call() -> None:
    after = {OTHER: "WR", FLEX_MAN: "FLEX"}
    assert saved_calls([look(WED, BEFORE, CALL)], after, KICKOFFS) == []


def test_the_star_over_someone_else_is_judged_against_who_really_sat() -> None:
    after = {STARTER: "WR", STAR: "FLEX"}
    assert saved_calls([look(WED, BEFORE, CALL)], after, KICKOFFS) == [
        LineupCall("WR", STAR, FLEX_MAN, made=True)
    ]


def test_a_made_call_survives_what_happens_after_the_deadline() -> None:
    """The star played Thursday; on Sunday the benched player came back in another spot."""
    kickoffs = {**KICKOFFS, STAR: THU}
    made = {STAR: "WR", FLEX_MAN: "FLEX"}
    later = {STAR: "WR", STARTER: "FLEX"}
    history = [look(WED, BEFORE, CALL), look(THU + timedelta(hours=1), made), look(SAT, later)]
    assert saved_calls(history, later, kickoffs) == [LineupCall("WR", STAR, STARTER, made=True)]


def test_a_later_call_replaces_one_that_could_still_be_made() -> None:
    newer = ("WR", OTHER, STARTER)
    history = [look(WED, BEFORE, CALL), look(SAT, BEFORE, newer)]
    assert saved_calls(history, BEFORE, KICKOFFS) == [LineupCall("WR", OTHER, STARTER, made=False)]


def test_a_later_call_does_not_replace_one_whose_deadline_passed() -> None:
    kickoffs = {**KICKOFFS, STAR: THU}
    history = [look(WED, BEFORE, CALL), look(SAT, BEFORE, ("WR", OTHER, STARTER))]
    assert saved_calls(history, BEFORE, kickoffs) == [LineupCall("WR", STAR, STARTER, made=False)]


def test_advice_first_given_after_kickoff_never_counts() -> None:
    assert saved_calls([look(SUN + timedelta(hours=1), BEFORE, CALL)], BEFORE, KICKOFFS) == []


def test_an_empty_spot_left_empty_counts_and_one_filled_counts_as_made() -> None:
    hole, call = {STARTER: "WR"}, ("FLEX", STAR, None)
    assert saved_calls([look(WED, hole, call)], hole, KICKOFFS) == [
        LineupCall("FLEX", STAR, None, made=False)
    ]
    filled = {STARTER: "WR", STAR: "FLEX"}
    assert saved_calls([look(WED, hole, call)], filled, KICKOFFS) == [
        LineupCall("FLEX", STAR, None, made=True)
    ]


def test_a_replay_never_touches_a_late_scratch() -> None:
    bench = LineupPlayer(STAR, "WR", 12.0, "BN")
    known_out = LineupPlayer(STARTER, "WR", 0.0, "WR")
    late_scratch = LineupPlayer(STARTER, "WR", 0.0, "WR", locked=True)
    assert replayed_calls(["WR"], [known_out, bench]) == [LineupCall("WR", STAR, STARTER)]
    assert replayed_calls(["WR"], [late_scratch, bench]) == []


def row(player: int, week: int, points: float, actual: float, position: str = "WR") -> Any:
    return {"player_id": player, "week": week, "points": points, "actual": actual,
            "position": position}  # fmt: skip


def test_week_one_has_no_guess() -> None:
    assert against_guess([]) is None
    assert against_guess([row(1, 1, 10, 12), row(2, 1, 8, 3)]) is None


def test_the_guess_is_his_average_in_earlier_games_only() -> None:
    g = against_guess(
        [
            row(1, 1, 99, 10),  # week 1 is only history
            row(1, 2, 18, 20),  # we miss by 2, the guess (10) by 10
            row(1, 4, 15, 9),  # we miss by 6, the guess (15) by 6: a tie, nobody's week
            row(2, 4, 5, 5, "QB"),  # his first game: no guess, so not compared
        ]
    )
    assert g is not None
    assert (g.won, g.lost) == (1, 0)
    assert (g.week_miss, g.week_guess_miss) == (6.0, 6.0)
    assert (g.season_miss, g.season_guess_miss) == (4.0, 8.0)
    assert g.closer_pct == 50 and g.by_position == {"WR": 50}


def test_a_losing_season_reads_below_zero() -> None:
    g = against_guess([row(1, 1, 0, 10), row(1, 2, 25, 10.0), row(1, 3, 25, 12)])
    assert g is not None and g.closer_pct < 0 and (g.won, g.lost) == (0, 2)
