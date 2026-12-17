"""ESPN's expected return dates (P4 step 13c, ADR-089): parsed, turned into missed weeks, and
only ever making an absence longer."""

from datetime import UTC, date, datetime

import pytest

from app.model.rest_of_season import _injury_for
from app.services.return_dates import weeks_missed
from app.sources.espn_injuries import parse_entry

DATE = "2026-12-16T21:36Z"


@pytest.mark.parametrize(
    ("details", "expected"),
    [
        ({"returnDate": "2027-01-04"}, date(2027, 1, 4)),
        ({"returnDate": "soon"}, None),  # not a date: ignored, never guessed
        ({}, None),
        (None, None),
    ],
)
def test_the_return_date_is_read_when_it_is_a_date(details: object, expected: date | None) -> None:
    raw = {"status": "Injured Reserve", "date": DATE, "details": details}
    entry = parse_entry("1", "2", raw)
    assert entry is not None and entry.return_date == expected


def kick(day: int) -> datetime:
    return datetime(2026, 12, day, 18, 0, tzinfo=UTC)


# weeks 15-17: Sunday Dec 20, Sunday Dec 27, and KC plays Saturday Jan 2 in week 17
KICKOFFS = {(15, "KC"): kick(20), (15, "NE"): kick(20), (16, "NE"): kick(27),
            (17, "KC"): datetime(2027, 1, 2, 18, tzinfo=UTC),
            (17, "NE"): datetime(2027, 1, 3, 18, tzinfo=UTC)}  # fmt: skip


@pytest.mark.parametrize(
    ("returns", "team", "missed"),
    [
        (date(2026, 12, 20), "KC", 0),  # "the next game": the usual placeholder, misses nothing
        (date(2026, 12, 21), "KC", 1),  # back the day after week 15's game
        (date(2027, 1, 2), "KC", 2),  # KC's week-17 game is that day: he plays it
        (date(2027, 1, 3), "KC", 3),  # KC played the day before
        (date(2027, 2, 1), "KC", 3),  # season over
        (date(2026, 12, 28), "KC", 2),  # KC has no week-16 game here: the week's first counts
        (None, "KC", 0),
    ],
)
def test_weeks_missed_counts_games_before_the_return(returns: date | None, team: str,
                                                     missed: int) -> None:  # fmt: skip
    assert weeks_missed(returns, team, (15, 16, 17), KICKOFFS) == missed


@pytest.mark.parametrize(
    ("status", "missed", "expected"),
    [
        # injured reserve with a "next game" placeholder: the 4-week rule still holds
        ("IR", 0, ["IR", "IR", "IR", "IR", None, None]),
        # injured reserve, back in 6 weeks: longer than the rule
        ("IR", 6, ["IR"] * 6),
        # questionable but out 3 more weeks by ESPN's date: out for those weeks
        ("Questionable", 3, ["Out", "Out", "Out", None, None, None]),
        # questionable, no date: the next game only, as before
        ("Questionable", 0, ["Questionable", None, None, None, None, None]),
        # no listed status: a stale date is ignored
        (None, 4, [None] * 6),
    ],
)
def test_the_date_only_ever_makes_an_absence_longer(
    status: str | None, missed: int, expected: list[str | None]
) -> None:
    assert [_injury_for(status, i, missed) for i in range(6)] == expected
