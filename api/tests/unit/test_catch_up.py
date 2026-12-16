"""P-27: when the game-day catch-up queues the stats ingest the worker missed."""

from datetime import UTC, datetime

from app.scripts.catch_up import ingest_due, last_scheduled_ingest


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


def test_last_scheduled_ingest_is_today_after_ten_utc_else_yesterday() -> None:
    assert last_scheduled_ingest(at(8, 14)) == at(8, 10)
    assert last_scheduled_ingest(at(8, 10)) == at(8, 10)
    assert last_scheduled_ingest(at(8, 9, 59)) == at(7, 10)


def test_tuesday_morning_with_the_laptop_off_at_ten_utc_is_due() -> None:
    # Tuesday 2026-12-08: last ingest Monday 17:00 UTC, laptop opened 14:00 UTC.
    assert ingest_due(at(7, 17), at(8, 14))


def test_an_ingest_that_already_ran_today_is_not_repeated() -> None:
    assert not ingest_due(at(8, 10, 0), at(8, 14))
    assert not ingest_due(at(8, 12), at(8, 14))


def test_before_ten_utc_yesterdays_run_is_enough() -> None:
    assert not ingest_due(at(7, 10, 5), at(8, 9))


def test_no_ingest_ever_is_due() -> None:
    assert ingest_due(None, at(8, 14))
