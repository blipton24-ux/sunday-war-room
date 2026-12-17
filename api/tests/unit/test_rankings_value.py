"""The 0-100 rest-of-season value on a log curve (ADR-090)."""

import pytest

from app.services.rankings import value


@pytest.mark.parametrize(
    ("edge", "expected"),
    [(11.7, 100), (8.3, 88), (4.6, 68), (1.0, 27), (0.1, 4), (0.0, 0), (-2.0, 0)],
)
def test_value_on_a_log_curve(edge: float, expected: int) -> None:
    assert value(edge, 11.7) == expected


def test_no_value_without_a_level_or_a_positive_best() -> None:
    assert value(None, 11.7) is None and value(3.0, None) is None and value(1.0, 0.0) is None
