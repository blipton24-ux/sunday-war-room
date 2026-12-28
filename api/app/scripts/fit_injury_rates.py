"""Measure injury rates by position and write them (P5 step 3, ADR-174).

    python -m app.scripts.fit_injury_rates --first 2013 --last 2023 --write

The playoff-odds replay holds the latest two seasons out, so the committed rates are fitted
on the seasons before them. See `app/model/injury_rates.py` for what counts as an injury.
"""

from __future__ import annotations

import argparse
import asyncio

import pandas as pd

from app.db.session import get_engine, get_sessionmaker
from app.model.injury_rates import measure_injury_rates, rates_file, rates_json
from app.services.history import load_game_rows, load_injury_rows, load_stat_rows


async def load(seasons: list[int]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    async with get_sessionmaker()() as db:
        frames = (
            await load_stat_rows(db, seasons),
            await load_injury_rows(db, seasons),
            await load_game_rows(db, seasons),
        )
    await get_engine().dispose()
    return frames


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=int, default=2013, help="first season (snaps from 2013)")
    parser.add_argument("--last", type=int, default=2023)
    parser.add_argument("--write", action="store_true", help="save the committed file")
    args = parser.parse_args()
    stats, injuries, games = asyncio.run(load(list(range(args.first, args.last + 1))))
    rates = measure_injury_rates(stats, injuries, games)
    for position, rate in rates.items():
        back = sum((n + 1) * p for n, p in enumerate(rate.lengths))
        print(
            f"{position}: miss next game {rate.onset:.1%} · mean length if back "
            f"{back / max(1 - rate.never_back, 1e-9):.1f} games · never back {rate.never_back:.0%}"
        )
    if args.write:
        fitted = f"{args.first}-{args.last} regular seasons"
        rates_file().write_text(rates_json(rates, fitted) + "\n", encoding="utf-8")
        print(f"wrote {rates_file().name}")


if __name__ == "__main__":
    main()
