"""Which projection a screen shows when more than one model version has a row (M-01)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.db.models import Projection
from app.services.versions import MIXED, choose_projections, shown_version

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def row(player: int, version: str, frozen: bool, minutes: int = 0, points: float = 1.0):
    return Projection(
        player_id=player,
        season=2026,
        week=9,
        scoring_key="k",
        points=points,
        p10=0.0,
        p50=points,
        p90=2.0,
        factors=[],
        model_version=version,
        computed_at=T0 + timedelta(minutes=minutes),
        frozen=frozen,
    )


def test_a_frozen_row_from_an_older_version_beats_a_fresh_current_row() -> None:
    rows = [row(1, "1.0.0", True, points=10.0), row(1, "1.1.0", False, minutes=5, points=12.0)]
    assert choose_projections(rows, "1.1.0")[1].points == 10.0


def test_without_a_frozen_row_the_current_version_wins_even_if_older_rows_are_newer() -> None:
    rows = [row(1, "1.1.0", False, minutes=0, points=12.0), row(1, "1.0.0", False, minutes=9)]
    assert choose_projections(rows, "1.1.0")[1].points == 12.0


def test_failing_both_the_newest_row_is_used() -> None:
    rows = [
        row(1, "0.8.0", False, minutes=0, points=3.0),
        row(1, "0.9.0", False, minutes=4, points=4.0),
    ]
    assert choose_projections(rows, "1.1.0")[1].points == 4.0


def test_players_are_chosen_independently() -> None:
    rows = [row(1, "1.0.0", True), row(2, "1.1.0", False)]
    chosen = choose_projections(rows, "1.1.0")
    assert chosen[1].model_version == "1.0.0" and chosen[2].model_version == "1.1.0"


def test_the_label_names_one_version_or_says_mixed() -> None:
    assert shown_version([], "1.1.0") == "1.1.0"
    assert shown_version([row(1, "1.0.0", True), row(2, "1.0.0", True)], "1.1.0") == "1.0.0"
    assert shown_version([row(1, "1.0.0", True), row(2, "1.1.0", False)], "1.1.0") == MIXED


def test_shadow_rows_never_reach_a_screen_until_its_version_ships(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import versions

    # both froze at the same kickoff, same refresh: before 10e the database order decided
    rows = [row(1, "2.0.0", True, points=14.0), row(1, "1.0.0", True, points=13.8)]
    assert choose_projections(rows, "1.0.0")[1].points == 13.8
    assert choose_projections(list(reversed(rows)), "1.0.0")[1].points == 13.8
    assert choose_projections([row(2, "2.0.0", False)], "1.0.0") == {}  # nothing else: nothing
    # the owner's preview shows the shadow version
    assert choose_projections(rows, "2.0.0", preview=True)[1].points == 14.0

    # shipped at T0 + 1 hour: older rows stay what users saw, newer ones show normally
    monkeypatch.setitem(versions.SHADOW, "2.0.0", T0 + timedelta(hours=1))
    assert choose_projections(rows, "2.0.0")[1].points == 13.8  # week computed before ship
    later = [row(3, "2.0.0", False, minutes=90, points=9.0), row(3, "1.0.0", False, minutes=95)]
    assert choose_projections(later, "2.0.0")[3].points == 9.0


def test_a_backtest_row_is_never_shown_on_a_screen() -> None:
    backfilled = row(1, "2.0.0", True, minutes=9, points=12.0)
    backfilled.source = "backtest"
    live = row(1, "1.0.0", True, points=10.0)
    assert choose_projections([live, backfilled], "2.0.0")[1].points == 10.0
    assert choose_projections([backfilled], "2.0.0") == {}


def test_the_unshipped_version_is_the_one_still_waiting_to_go_live() -> None:
    from datetime import UTC, datetime

    from app.services.versions import unshipped_version

    shipped = datetime(2026, 12, 16, tzinfo=UTC)
    assert unshipped_version({"2.0.0": shipped}) is None
    assert unshipped_version({"2.0.0": shipped, "2.2.0": None}) == "2.2.0"
    assert unshipped_version() is None  # today: 2.0.0 and 2.1.0 both live
