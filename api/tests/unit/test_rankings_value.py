"""The 0-100 rest-of-season value on an S-curve (ADR-091)."""

import pytest

from app.services.rankings import value


@pytest.mark.parametrize(
    ("edge", "expected"),
    [(11.7, 100), (8.0, 87), (4.6, 67), (0.0, 35), (-1.1, 29), (-2.4, 22), (-8.0, 6), (-30.0, 0)],
)
def test_value_on_an_s_curve(edge: float, expected: int) -> None:
    """Best edge 11.7 (half PPR): the last starter lands near 35, bench players above 0."""
    assert value(edge, 11.7) == expected


def test_the_curve_scales_with_the_league() -> None:
    """A league with half the edges gets the same values for half the points."""
    assert value(4.0, 5.85) == value(8.0, 11.7) and value(-1.2, 5.85) == value(-2.4, 11.7)


def test_no_value_without_a_level_or_a_positive_best() -> None:
    assert value(None, 11.7) is None and value(3.0, None) is None and value(1.0, 0.0) is None
