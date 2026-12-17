"""Recompute the ranges on stored backtest rows after the range fit changes (ADR-092).

    python -m app.scripts.refresh_backtest_ranges            # dry run: coverage before / after
    python -m app.scripts.refresh_backtest_ranges --write    # store the new ranges

A backfilled week (`projections.source = "backtest"`, ADR-087) got its range from
`apply_range(points, position, the league's ranges)` alone, so it can be recomputed exactly from
the stored projection. Only backtest rows of the current method version change; a projection made
before kickoff (`source = "live"`) is a record and is never rewritten.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import defaultdict

from sqlalchemy import select, update

from app.db.models import League, Player, Projection, ProjectionGrade
from app.db.session import get_sessionmaker
from app.model.distribution import apply_range, load_ranges
from app.model.ml.train import METHOD_VERSION


async def refresh(write: bool) -> dict[str, tuple[int, float, float]]:
    """Per scoring key: rows, share inside the 80% range before and after (graded rows)."""
    out: dict[str, tuple[int, float, float]] = {}
    async with get_sessionmaker()() as db:
        rules = {
            k: r
            for k, r in (await db.execute(select(League.scoring_key, League.scoring_rules))).all()
            if k
        }
        rows = (
            await db.execute(
                select(Projection, Player.position, ProjectionGrade.actual_points)
                .join(Player, Player.id == Projection.player_id)
                .outerjoin(ProjectionGrade, ProjectionGrade.projection_id == Projection.id)
                .where(
                    Projection.model_version == METHOD_VERSION,
                    Projection.source == "backtest",
                )
            )
        ).all()
        by_key: dict[str, list[tuple[Projection, str, float | None]]] = defaultdict(list)
        for proj, position, actual in rows:
            by_key[proj.scoring_key].append((proj, str(position), actual))
        for key, group in by_key.items():
            if key not in rules:
                continue  # no league uses this scoring any more
            ranges = load_ranges(METHOD_VERSION).for_rules(rules[key])
            before = after = graded = 0
            changes = []
            for proj, position, result in group:
                p10, p50, p90 = apply_range(proj.points, position, ranges)
                if result is not None:
                    graded += 1
                    before += proj.p10 <= result <= proj.p90
                    after += p10 <= result <= p90
                changes.append({"id": proj.id, "p10": p10, "p50": p50, "p90": p90})
            if write:
                for i in range(0, len(changes), 1000):
                    await db.execute(update(Projection), changes[i : i + 1000])
            out[key] = (len(group), before / max(graded, 1), after / max(graded, 1))
        if write:
            await db.commit()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="store the new ranges")
    args = parser.parse_args()
    for key, (n, before, after) in asyncio.run(refresh(args.write)).items():
        print(f"{key[:12]}: {n:,} rows, inside the range {before:.1%} -> {after:.1%}")
    if not args.write:
        print("dry run: nothing stored (add --write)")


if __name__ == "__main__":
    main()
