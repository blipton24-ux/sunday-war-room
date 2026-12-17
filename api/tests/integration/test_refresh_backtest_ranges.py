"""Refreshing stored backtest ranges after the range fit changes (ADR-092)."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import League, Player, Projection
from app.model.distribution import apply_range, load_ranges
from app.model.ml.train import METHOD_VERSION
from app.model.scoring import REFERENCE_RULES, scoring_key
from app.scripts import refresh_backtest_ranges


async def test_backtest_rows_get_new_ranges_and_live_rows_never_change(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = scoring_key(REFERENCE_RULES)
    wr = Player(sleeper_id="1", name="A Receiver", position="WR")
    db.add_all([League(platform="sleeper", external_id="1", season=2026, name="L",
                       scoring_rules=REFERENCE_RULES, scoring_key=key), wr])  # fmt: skip
    await db.flush()

    def row(week: int, source: str) -> Projection:
        return Projection(player_id=wr.id, season=2026, week=week, scoring_key=key, points=8.0,
                          p10=1.0, p50=8.0, p90=9.0, factors=[], model_version=METHOD_VERSION,
                          frozen=True, source=source)  # fmt: skip

    db.add_all([row(1, "backtest"), row(2, "live")])
    await db.commit()
    monkeypatch.setattr(
        refresh_backtest_ranges,
        "get_sessionmaker",
        lambda: async_sessionmaker(db.bind, expire_on_commit=False),
    )

    await refresh_backtest_ranges.refresh(write=False)
    db.expire_all()
    assert {p.p90 for p in await db.scalars(select(Projection))} == {9.0}  # dry run: no change

    await refresh_backtest_ranges.refresh(write=True)
    db.expire_all()
    by_week = {p.week: p for p in await db.scalars(select(Projection))}
    expected = apply_range(8.0, "WR", load_ranges(METHOD_VERSION).for_rules(REFERENCE_RULES))
    assert (by_week[1].p10, by_week[1].p50, by_week[1].p90) == expected
    assert (by_week[2].p10, by_week[2].p90) == (1.0, 9.0)  # made before kickoff: a record
