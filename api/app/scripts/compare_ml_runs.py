"""Compare two cached ML evaluation runs game by game (P4 step 7: the keep rule for experiments).

    python -m app.scripts.compare_ml_runs --base ml-a.pkl --cand ml-b.pkl
    python -m app.scripts.compare_ml_runs --base ml-a.pkl --cand ml-b.pkl --report out.md

Each cache is what `evaluate_ml --cache` writes. Both runs are graded on exactly the same
player-games (actual points, season average and injury marking come from the 1.0.0 backtest
rows, as in `evaluate_ml`), and the candidate is kept only if ADR-061's ship rule passes with the
base run in place of the live model: better beyond chance on the test seasons pooled, better in
3 of 4 seasons, no position worse by more than 0.05 (ADR-067, ADR-070).
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from app.model import compare, metrics
from app.model.ml.features import SKILL
from app.scripts import backtest
from app.scripts.evaluate_ml import FORMATS, KEY

FORMAT_ORDER = ("half", "full", "standard")


def load_run(path: Path) -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = pd.read_pickle(path).to_dict()
    return frames


def paired_runs(
    scoring: str, base: pd.DataFrame, cand: pd.DataFrame, seasons: Sequence[int]
) -> pd.DataFrame:
    """The two runs on the same skill-position player-games, with 1.0.0's graded rows for
    actual points, the season average and injury marking."""
    history = asyncio.run(backtest.load(list(range(min(seasons) - 1, max(seasons) + 1)), scoring))
    rows = backtest.walk_forward(history, list(seasons), positions=SKILL).drop(columns="proj")
    both = base[[*KEY, "proj"]].merge(cand[[*KEY, "proj"]], on=KEY, suffixes=("_b", "_c"))
    rows = rows.merge(both, on=KEY, how="inner")
    return compare.pair(
        rows.drop(columns="proj_c").rename(columns={"proj_b": "proj"}),
        rows.drop(columns="proj_b").rename(columns={"proj_c": "proj"}),
    )


def rank(paired: pd.DataFrame, col: str) -> float:
    g = paired[paired["startable"] & ~paired["left_out"]]
    return float(metrics.grade(g.assign(proj=g[col]))["rank_corr"])


def render(paired: dict[str, pd.DataFrame], base: str, cand: str) -> str:
    out = [f"# {cand} against {base}", ""]
    out.append("Startable players, all weeks, injury games left out; change = candidate - base, "
               "negative is better. Keep rule: ADR-061's ship rule with the base run in place of "
               "the live model.")  # fmt: skip
    out.append("")
    out.append("| Format | Games | Base | Candidate | Change | 95% interval | Rank base | "
               "Rank candidate | Keep |")  # fmt: skip
    out.append("|---|---|---|---|---|---|---|---|---|")
    verdicts = {}
    for fmt in FORMAT_ORDER:
        p = paired[fmt]
        e = compare.ship_evidence(p)
        v = compare.ship_rule(e, needs_final=False)
        verdicts[fmt] = (e, v)
        d = e.pooled
        out.append(
            f"| {fmt} | {d.n:,} | {d.base_mae:.3f} | {d.cand_mae:.3f} | {d.change:+.3f} | "
            f"{d.low:+.3f} to {d.high:+.3f} | {rank(p, 'proj_base'):.3f} | "
            f"{rank(p, 'proj_cand'):.3f} | {'yes' if v.kept else 'no'} |"
        )
    e, v = verdicts["half"]
    out += ["", "Half PPR by season and position:", ""]
    out.append("| Slice | Base | Candidate | Change | 95% interval |")
    out.append("|---|---|---|---|---|")
    for label, d in [*((str(s), d) for s, d in e.seasons.items()), *e.positions.items()]:
        out.append(f"| {label} | {d.base_mae:.3f} | {d.cand_mae:.3f} | {d.change:+.3f} | "
                   f"{d.low:+.3f} to {d.high:+.3f} |")  # fmt: skip
    for fmt in FORMAT_ORDER:
        reasons = verdicts[fmt][1].reasons
        if reasons:
            out.append(f"\n{fmt}: not kept because " + "; ".join(reasons) + ".")
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="earlier run's cache")
    parser.add_argument("--cand", type=Path, required=True, help="candidate run's cache")
    parser.add_argument("--test", type=int, nargs="+", default=[2022, 2023, 2024, 2025])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    seasons = sorted(args.test)
    base, cand = load_run(args.base), load_run(args.cand)
    paired = {fmt: paired_runs(fmt, base[fmt], cand[fmt], seasons) for fmt in FORMATS}
    text = render(paired, args.base.stem, args.cand.stem)
    print(text)
    if args.report:
        args.report.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
