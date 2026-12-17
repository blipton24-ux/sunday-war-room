"""Kickers and defenses in model 2.x against 1.0.0: the ship test (P4 step 12d).

    python -m app.scripts.evaluate_team --cache /runs/team-eval.pkl \
        --report /docs/Build-Plan/Ship-Report-K-DEF.md

Walk-forward exactly as for the skill positions (ADR-061, ADR-065; `team_walk_forward`): the
test seasons 2022-2025, then the 2026 weeks played so far as the one look. Both models are
graded on the same kicker- and defense-games, startable = each week's top 12 by season average.
The ship rule is read for K and DEF separately, in Sleeper half PPR and in every followed
league's own scoring (owner, 2026-12-16): a position ships only if it passes in all of them.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import select

from app.db.models import League
from app.db.session import get_engine, get_sessionmaker
from app.model import compare
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.team import TEAM_POSITIONS, team_training_table
from app.model.ml.walk_forward import team_walk_forward
from app.model.scoring import scoring_key
from app.scripts import backtest
from app.scripts.report_shape import shape_report

# The report's Question and "What we did about it" (ADR-094 report template).
QUESTION = (
    "Do the kicker and defense models beat 1.0.0 under the ship rule, each position on its own?"
)
USED_FOR = (
    "The ship call for kickers and defenses: "
    "[ADR-088](../Decisions/ADR-088-P4-Kickers-And-Defenses-2-1-0.md)."
)

SEASON = 2026
TEST_SEASONS = (2022, 2023, 2024, 2025)
KEY = ["gsis_id", "season", "week"]
HALF = "Sleeper half PPR"


async def formats() -> dict[str, Mapping[str, float]]:
    """Report label -> rules: Sleeper half PPR, then each league followed this season."""
    out: dict[str, Mapping[str, float]] = {HALF: backtest.SCORING["half"]}
    async with get_sessionmaker()() as db:
        for lg in (await db.scalars(select(League).where(League.season == SEASON))).all():
            key = lg.scoring_key or scoring_key(lg.scoring_rules)
            if all(key != scoring_key(dict(r)) for r in out.values()):
                out[f"{lg.name} ({lg.platform})"] = lg.scoring_rules
    await get_engine().dispose()
    return out


def ml_projections(
    first: int, rules: Mapping[str, Mapping[str, float]], cache: Path | None
) -> dict[str, pd.DataFrame]:
    if cache is not None and cache.exists():
        frames: dict[str, pd.DataFrame] = pd.read_pickle(cache).to_dict()
        return frames

    async def _load() -> ModelData:
        async with get_sessionmaker()() as db:
            data = await load_model_data(db, list(range(first, SEASON + 1)))
        await get_engine().dispose()
        return data

    started = time.time()
    data = asyncio.run(_load())
    seasons = range(first, SEASON + 1)
    tables = {p: team_training_table(data, seasons, p) for p in TEAM_POSITIONS}
    out = team_walk_forward(
        tables, first, [*TEST_SEASONS, SEASON], rules,
        progress=lambda m: print(f"{(time.time() - started) / 60:5.1f} min  {m}", file=sys.stderr,
                                 flush=True),
    )  # fmt: skip
    if cache is not None:
        pd.Series(out).to_pickle(cache)
    return out


def paired(rules: Mapping[str, float], ml: pd.DataFrame, seasons: Sequence[int]) -> pd.DataFrame:
    """1.0.0 and the ML model on the same kicker- and defense-games of `seasons`."""
    history = asyncio.run(
        backtest.load(list(range(min(seasons) - 1, max(seasons) + 1)), rules=rules)
    )
    base = backtest.walk_forward(history, list(seasons), positions=TEAM_POSITIONS)
    rows = base.merge(ml[[*KEY, "proj"]], on=KEY, how="inner", suffixes=("", "_ml"))
    cand = rows.drop(columns="proj").rename(columns={"proj_ml": "proj"})
    if len(rows) < len(base):
        print(f"{len(base) - len(rows):,} of {len(base):,} games have no ML projection",
              file=sys.stderr)  # fmt: skip
    return compare.pair(rows.drop(columns="proj_ml"), cand)


Results = dict[str, dict[str, tuple[compare.ShipEvidence, compare.Verdict]]]


def judge(rules: Mapping[str, Mapping[str, float]], ml: dict[str, pd.DataFrame]) -> Results:
    """position -> format -> (evidence, verdict)."""
    out: Results = {p: {} for p in TEAM_POSITIONS}
    for name, r in rules.items():
        frame = ml[name]
        test = paired(r, frame[frame["season"].isin(TEST_SEASONS)], TEST_SEASONS)
        final = paired(r, frame[frame["season"] == SEASON], [SEASON])
        for position in TEAM_POSITIONS:
            t = test[test["position"] == position]
            f = final[final["position"] == position]
            e = compare.ship_evidence(t, f)
            out[position][name] = (e, compare.ship_rule(e))
    return out


def _cells(d: compare.Diff) -> str:
    return (f"{d.n:,} | {d.base_mae:.3f} | {d.cand_mae:.3f} | {d.change:+.3f} | "
            f"{d.low:+.3f} to {d.high:+.3f} | {compare._flag(d)}")  # fmt: skip


def render(results: Results, weeks: list[int]) -> str:
    lines = [
        "---",
        "title: Ship Report K and DEF",
        f"date: {datetime.now(UTC).date().isoformat()}",
        "tags: [build-plan, p4, model]",
        "---",
        "",
        "# Ship Report: kickers and defenses (P4 step 12d)",
        "",
        "The kicker and defense models against 1.0.0, walk-forward on the test seasons "
        f"{TEST_SEASONS[0]}-{TEST_SEASONS[-1]} and the 2026 weeks {weeks[0]}-{weeks[-1]}, on the "
        "same games: each week's top 12 by season average, injury games left out, average miss "
        "in points (negative change is better). Each position ships on its own, only if it "
        "passes the ship rule (ADR-061) in Sleeper half PPR and in every followed league's "
        "scoring. Generated by `python -m app.scripts.evaluate_team`.",
        "",
    ]
    for position, by_format in results.items():
        ships = all(v.kept for _, v in by_format.values())
        lines += [f"## {position}: {'passes' if ships else 'does not pass'}", ""]
        for name, (e, verdict) in by_format.items():
            lines += [
                f"### {name}: {'passes' if verdict.kept else 'fails'}",
                *([""] + [f"- {r}" for r in verdict.reasons] if verdict.reasons else []),
                "",
                "| Seasons | Games | 1.0.0 miss | 2.x miss | Change | 95% interval | Result |",
                "|---|---|---|---|---|---|---|",
                *[f"| {s} | {_cells(d)} |" for s, d in e.seasons.items()],
                f"| **Test seasons** | {_cells(e.pooled)} |",
            ]
            if e.final is not None:
                lines.append(f"| **2026** | {_cells(e.final)} |")
            lines.append("")
    lines += ["Related: [P4 Build Plan](P4-Build-Plan.md), "
              "[Ship Report 2026](Ship-Report-2026.md)", ""]  # fmt: skip
    return shape_report("\n".join(lines), QUESTION, USED_FOR)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=int, default=2016, help="first training season")
    parser.add_argument("--cache", type=Path, help="the ML projections (delete to retrain)")
    parser.add_argument("--report", type=Path, help="write the Ship Report here")
    args = parser.parse_args()

    rules = asyncio.run(formats())
    ml = ml_projections(args.first, rules, args.cache)
    weeks = sorted(int(w) for w in ml[HALF].query("season == @SEASON")["week"].unique())
    report = render(judge(rules, ml), weeks)
    print(report)
    if args.report:
        args.report.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
