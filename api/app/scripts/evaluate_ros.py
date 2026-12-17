"""Rest-of-season value from the ML model against 1.0.0 and the naive average (P4 step 13b,
ADR-077).

    python -m app.scripts.evaluate_ros --cache /runs/ros-eval.pkl \
        --report /docs/Build-Plan/ROS-Evaluation-Report.md

The rest-of-season backtest (`backtest.rest_of_season_backtest`) on the test seasons 2022-2025:
from weeks 4, 8 and 12, every player with 3+ games so far is projected per remaining week
through week 17 (missed games count as 0), half PPR. The ML model is trained on the seasons
before plus that season's games before the start week (`team.train_with_team`), then carried
across the schedule with only what was known then (`ml.rest_of_season`). ADR-077: the separate
long-range model (backlog M-15) is built only if a position still loses to the naive average.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from app.db.session import get_engine, get_sessionmaker
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.rest_of_season import ml_rest_of_season
from app.model.ml.team import train_with_team
from app.model.rest_of_season import Horizon
from app.scripts import backtest
from app.scripts.report_shape import shape_report

# The report's Question and "What we did about it" (ADR-094 report template).
QUESTION = (
    "Do 2.1.0's weekly projections, carried across the remaining weeks, beat a naive "
    "average for the rest of the season?"
)
USED_FOR = (
    "Decided whether rest of season needs its own long-range model (P4 step 13b, [P4 "
    "Build Plan](P4-Build-Plan.md))."
)

TEST_SEASONS = (2022, 2023, 2024, 2025)
BOOTSTRAP = 2000
SEED = 2026


def run(first: int, cache: Path | None) -> pd.DataFrame:
    if cache is not None and cache.exists():
        frame: pd.DataFrame = pd.read_pickle(cache)
        return frame

    async def _load() -> ModelData:
        async with get_sessionmaker()() as db:
            data = await load_model_data(db, list(range(first, max(TEST_SEASONS) + 1)))
        await get_engine().dispose()
        return data

    started = time.time()
    data = asyncio.run(_load())
    seasons = list(range(min(TEST_SEASONS) - 1, max(TEST_SEASONS) + 1))
    history = asyncio.run(backtest.load(seasons, "half"))
    rules = backtest.SCORING["half"]
    frames = []
    for season in TEST_SEASONS:
        base = backtest.rest_of_season_backtest(history, season)  # 1.0.0 and naive
        schedule = backtest.schedule_from_history(history, season)
        cur = history[history["season"] == season]
        for start in backtest.ROS_FROM_WEEKS:
            rows = base[base["start"] == start].reset_index(drop=True)
            before = cur[(cur["week"] < start) & cur["gsis_id"].isin(rows["gsis_id"])]
            team = before.sort_values("week").groupby("gsis_id")["team"].last()
            targets = rows[["gsis_id", "position"]].assign(team=rows["gsis_id"].map(team))
            weeks = tuple(range(start, backtest.ROS_LAST_WEEK + 1))
            horizon = Horizon(weeks, dict.fromkeys(weeks, 1.0), frozenset())
            models = train_with_team(data, first, season, upto=(season, start))
            ml = ml_rest_of_season(models, data, targets, season, horizon, schedule, rules)
            per_week = ml["ros_points"].to_numpy() / len(weeks)
            frames.append(rows.assign(season=season, proj_ml=per_week))
            print(f"{(time.time() - started) / 60:5.1f} min  {season} from week {start}",
                  file=sys.stderr, flush=True)  # fmt: skip
    out = pd.concat(frames, ignore_index=True)
    if cache is not None:
        out.to_pickle(cache)
    return out


def _mae(g: pd.DataFrame, col: str) -> float:
    return float((g[col] - g["actual"]).abs().mean())


def _rank(g: pd.DataFrame, col: str) -> float:
    corrs = [grp[col].rank().corr(grp["actual"].rank())
             for _, grp in g.groupby(["season", "start", "position"]) if len(grp) > 2]  # fmt: skip
    return float(pd.Series(corrs).mean())


def interval(g: pd.DataFrame, a: str, b: str) -> tuple[float, float, float]:
    """Change in average miss (a - b) and its 95% interval, resampling players' seasons."""
    diff = ((g[a] - g["actual"]).abs() - (g[b] - g["actual"]).abs()).to_numpy()
    rng = np.random.default_rng(SEED)
    draws = rng.choice(diff, size=(BOOTSTRAP, len(diff)), replace=True).mean(1)
    return float(diff.mean()), float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))


def render(r: pd.DataFrame) -> str:
    def cells(g: pd.DataFrame, a: str, b: str) -> str:
        change, low, high = interval(g, a, b)
        flag = "better" if high < 0 else "worse" if low > 0 else "noise"
        return f"{change:+.3f} | {low:+.3f} to {high:+.3f} | {flag}"

    lines = [
        "---",
        "title: ROS Evaluation Report",
        f"date: {datetime.now(UTC).date().isoformat()}",
        "tags: [build-plan, p4, model, rest-of-season]",
        "---",
        "",
        "# Rest-of-season evaluation: model 2.1.0 carried across (P4 step 13b)",
        "",
        "Rest-of-season backtest on 2022-2025, from weeks 4, 8 and 12: projected points per "
        "remaining week through week 17 against actual (missed games count as 0), half PPR, "
        "players with 3+ games so far. **Naive**: the season-to-date average for every "
        "remaining game. Average miss per week (lower is better); change against naive, with a "
        "95% interval over players. ADR-077: a separate long-range model only if a position "
        "still loses to naive. Generated by `python -m app.scripts.evaluate_ros`.",
        "",
        "| Position | Players | 1.0.0 | 2.1.0 | Naive | 2.1.0 - naive | 95% interval | Result "
        "| Rank 2.1.0 | Rank naive |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for label, g in [*((str(p), g) for p, g in r.groupby("position")), ("**All**", r)]:
        lines.append(f"| {label} | {len(g):,} | {_mae(g, 'proj'):.3f} | {_mae(g, 'proj_ml'):.3f} "
                     f"| {_mae(g, 'naive'):.3f} | {cells(g, 'proj_ml', 'naive')} "
                     f"| {_rank(g, 'proj_ml'):.3f} | {_rank(g, 'naive'):.3f} |")  # fmt: skip
    lines += ["", "By season and start week (all positions):", "",
              "| Season | From week | Players | 1.0.0 | 2.1.0 | Naive |",
              "|---|---|---|---|---|---|"]  # fmt: skip
    for (season, start), g in r.groupby(["season", "start"]):
        lines.append(f"| {season} | {start} | {len(g):,} | {_mae(g, 'proj'):.3f} "
                     f"| {_mae(g, 'proj_ml'):.3f} | {_mae(g, 'naive'):.3f} |")  # fmt: skip
    lines += ["", "Related: [P4 Build Plan](P4-Build-Plan.md), "
              "[ADR-077](../Decisions/ADR-077-P4-Rest-Of-Season-Points-Over-Replacement.md)",
              ""]  # fmt: skip
    return shape_report("\n".join(lines), QUESTION, USED_FOR)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=int, default=2016, help="first training season")
    parser.add_argument("--cache", type=Path, help="the results (delete to rerun)")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = render(run(args.first, args.cache))
    print(report)
    if args.report:
        args.report.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
