"""M-38 check (ADR-085): what a missing betting line does to model 2.0.0, and whether our
estimate fixes it. On a season where every game has a line, every skill player-game is
projected three ways with the live training: the real line, the line removed (what the model
did before), and the line removed then estimated from the teams' scoring. Each is compared
with the real-line projection.

    python -m app.scripts.check_missing_lines --season 2025 --out <report.md>
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from app.db.session import get_sessionmaker
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.features import SKILL, TARGET_COLUMNS, _team_sides, build_features
from app.model.ml.project import project
from app.scripts import backtest
from app.scripts.report_shape import shape_report
from app.services.trainings import live_training, models_of

# The report's Question and "What we did about it" (ADR-094 report template).
QUESTION = (
    "What does a missing betting line do to the model's projections, and how close does "
    "an estimated line land?"
)
USED_FOR = (
    "Games with no line get an estimated one: "
    "[ADR-085](../Decisions/ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md) "
    "(backlog M-38)."
)

ADR = "../Decisions/ADR-085-P4-Missing-Lines-Estimated-From-Team-Scoring.md"


def without_lines(data: ModelData, season: int) -> ModelData:
    games = data.games.copy()
    gone = games["season"] == season
    games.loc[gone, ["spread_line", "total_line"]] = np.nan
    return replace(data, games=games)


def summary(name: str, gap: pd.Series) -> str:
    return (f"| {name} | {gap.abs().mean():.2f} | {gap.mean():+.2f} | "
            f"{(gap.abs() > 1).mean():.0%} | {(gap.abs() > 3).mean():.0%} |")  # fmt: skip


async def run(season: int) -> str:
    async with get_sessionmaker()() as db:
        live = await live_training(db)
        if live is None:
            raise SystemExit("no live training")
        data = await load_model_data(db, [season - 1, season])
    models = models_of(live)
    stats = data.stats
    targets = stats[(stats["season"] == season) & stats["position"].isin(SKILL)]
    targets = targets[list(TARGET_COLUMNS)].dropna().reset_index(drop=True)
    blank = without_lines(data, season)
    rules = backtest.SCORING["half"]
    pts = {
        "real": project(models, build_features(data, targets), rules)["points"],
        "removed": project(models, build_features(blank, targets, fill_lines=False), rules)[
            "points"
        ],
        "estimated": project(models, build_features(blank, targets), rules)["points"],
    }
    real_sides = _team_sides(data.games, estimate=False)
    est_sides = _team_sides(blank.games)
    key = ["season", "week", "team"]
    both = real_sides[real_sides["season"] == season][
        [*key, "implied_team", "spread", "total"]
    ].merge(est_sides[[*key, "implied_team", "spread", "total"]], on=key, suffixes=("", "_est"))
    lines = [
        "---",
        f'title: "Missing betting lines check ({season})"',
        f"date: {date.today().isoformat()}",
        "tags: [model, data-quality, p4]",
        "---",
        f"# Missing betting lines check ({season}, half PPR)",
        "",
        f"Model 2.0.0 (live training {live.id}), {len(targets):,} skill player-games of {season}, "
        "each projected with the real line, with the line removed, and with the line removed then "
        f"estimated from the teams' scoring ([ADR-085]({ADR})). "
        "Gap = that projection minus the real-line projection.",
        "",
        "| Line | Average gap | Average lean | Off by more than 1 point | Off by more than 3 |",
        "|---|---|---|---|---|",
        summary("Removed (before the fix)", pts["removed"] - pts["real"]),
        summary("Estimated (the fix)", pts["estimated"] - pts["real"]),
        "",
        "The estimate against the real lines, per team-game:",
        "",
        "| | Average error | Average lean |",
        "|---|---|---|",
    ]
    for col, label in (("implied_team", "Team's implied score"), ("spread", "Spread"),
                       ("total", "Total")):  # fmt: skip
        err = both[f"{col}_est"] - both[col]
        lines.append(f"| {label} | {err.abs().mean():.2f} | {err.mean():+.2f} |")
    return shape_report(
        "\n".join(lines) + "\n\nRelated: [Improvement Backlog](Improvement-Backlog.md)\n",
        QUESTION,
        USED_FOR,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--season", type=int, default=2025)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    report = asyncio.run(run(args.season))
    print(report)
    if args.out:
        args.out.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
