"""Fit the ML model's ranges per position and scoring family (P4 step 8, ADR-079).

    python -m app.scripts.fit_ranges --cache ml.pkl --team-cache team-eval.pkl --write

Reads a cached four-season walk-forward run (`evaluate_ml --cache`): every skill-position
player-game's ML projection and actual score, in standard, half and full PPR. For each family it
fits the residual-quantile method (`distribution.fit_calibration`, ADR-031 reuse 2) on all four
test seasons, and checks coverage honestly: fit on three seasons, check on the fourth, rotate.
Kickers and defenses (2.1.0, ADR-088) are fitted from `evaluate_team --cache` in Sleeper half
PPR, the same fit in every family (their scoring does not depend on points per catch); without
`--team-cache` they keep 1.0.0's fits. `--write` saves `ranges-<METHOD_VERSION>.json`.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from app.model.distribution import (
    BAND_EDGES,
    BANDED_POSITIONS,
    FAMILIES,
    Calibration,
    RangeSet,
    apply_range,
    fit_calibration,
    load_calibration,
    range_file,
)
from app.model.ml.train import METHOD_VERSION
from app.model.projection import MODEL_VERSION
from app.scripts.backtest import SCORING
from app.scripts.compare_ml_runs import load_run
from app.scripts.evaluate_ml import paired_frames
from app.scripts.report_shape import shape_report

# The report's Question and "What we did about it" (ADR-094 report template).
QUESTION = "Do the 80% ranges hold about 80% of actual scores, by scoring family and position?"
USED_FOR = (
    "Ranges per scoring family: "
    "[ADR-079](../Decisions/ADR-079-P4-Ranges-Per-Scoring-Family.md); spreads per "
    "projection band: [ADR-092](../Decisions/ADR-092-P4-Ranges-Per-Projection-Band.md)."
)

RANGES_VERSION = METHOD_VERSION
KEEP_FROM_1_0_0 = ("K", "DEF")  # 1.0.0's method and ranges until step 12


def graded(fmt: str, ml: pd.DataFrame, seasons: Sequence[int]) -> pd.DataFrame:
    """position, season, proj (the ML model's), actual, proj_100 (1.0.0's) per player-game."""
    p = paired_frames(fmt, ml, seasons)
    return pd.DataFrame(
        {"position": p["position"], "season": p["season"], "proj": p["proj_cand"],
         "actual": p["actual"], "proj_100": p["proj_base"]}
    )  # fmt: skip


def team_graded(team: dict[str, pd.DataFrame], seasons: Sequence[int]) -> pd.DataFrame:
    """Kicker and defense games of `seasons`, from `evaluate_team`'s cache, in half PPR."""
    from app.scripts.evaluate_team import HALF, paired

    ml = team[HALF]
    p = paired(SCORING["half"], ml[ml["season"].isin(list(seasons))], seasons)
    return pd.DataFrame({"position": p["position"], "season": p["season"], "proj": p["proj_cand"],
                         "actual": p["actual"], "proj_100": p["proj_base"]})  # fmt: skip


def band_coverage(frame: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    """Share inside the range per projection band, QB/RB/WR/TE (ADR-092)."""
    skill = frame["position"].isin(BANDED_POSITIONS).to_numpy()
    band = np.searchsorted(np.asarray(BAND_EDGES), frame["proj"].to_numpy(float), side="right")
    inside = t["inside"].to_numpy()[skill]
    return pd.Series(inside).groupby(band[skill]).mean()


def tails(frame: pd.DataFrame, cal: Calibration, col: str = "proj") -> pd.DataFrame:
    """Per row: below the 10th percentile, inside the range, above the 90th."""
    pairs = zip(frame[col], frame["position"], strict=True)
    ranges = np.array([apply_range(x, str(pos), cal) for x, pos in pairs])
    below = frame["actual"].to_numpy() < ranges[:, 0]
    above = frame["actual"].to_numpy() > ranges[:, 2]
    return pd.DataFrame({"position": frame["position"].to_numpy(), "below": below,
                         "above": above, "inside": ~(below | above)})  # fmt: skip


def held_out(
    frame: pd.DataFrame, fmt: str, banded: Sequence[str] = BANDED_POSITIONS
) -> pd.DataFrame:
    """Coverage with each season checked by ranges fit on the other seasons. Rows come back
    season by season (`held_out_order` gives the matching frame order)."""
    parts = []
    for season in sorted(frame["season"].unique()):
        fit_on = frame[frame["season"] != season]
        cal = fit_calibration(fit_on, RANGES_VERSION, f"held out {season}, {fmt}", banded)
        parts.append(tails(frame[frame["season"] == season], cal))
    return pd.concat(parts, ignore_index=True)


def held_out_order(frame: pd.DataFrame) -> pd.DataFrame:
    """`frame` in the row order `held_out` returns."""
    ordered: pd.DataFrame = pd.concat(
        [frame[frame["season"] == s] for s in sorted(frame["season"].unique())], ignore_index=True
    )
    return ordered


def band_coverage_held(frame: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    return band_coverage(held_out_order(frame), t)


def summary(t: pd.DataFrame) -> pd.DataFrame:
    return t.groupby("position")[["below", "inside", "above"]].mean()


BAND_NAMES = ("under 5", "5-10", "10-15", "15 and up")


def render(
    rows: list[tuple[str, str, pd.Series, float, float]],
    bands: Sequence[tuple[str, pd.Series, pd.Series]] = (),
) -> str:
    out = [
        "---", f"title: Ranges report (model {RANGES_VERSION})", "tags: [p4, model, ranges]",
        "---", f"# Ranges report: model {RANGES_VERSION}", "",
        "Generated by `python -m app.scripts.fit_ranges`. Share of actual scores below the "
        "10th percentile, inside the range and above the 90th (target about 10 / 80 / 10), all "
        "player-games of 2022-2025, everything counted (kickers and defenses: their own walk-"
        "forward, `evaluate_team`, ADR-088). **New** ranges are fitted "
        "per scoring family on three test seasons and checked on the fourth, rotating "
        "([ADR-079](../Decisions/ADR-079-P4-Ranges-Per-Scoring-Family.md)); the shipped ranges "
        "are fitted on all four. **Borrowed** is the ML model with 1.0.0's half-PPR ranges, "
        "for comparison. Median width: the 90th minus the 10th percentile.", "",
        "| Family | Position | New: below / inside / above | Borrowed inside | "
        "Median width |",
        "|---|---|---|---|---|",
    ]  # fmt: skip
    for fmt, pos, new, old_inside, width in rows:
        out.append(f"| {fmt} | {pos} | {new['below']:.1%} / **{new['inside']:.1%}** / "
                   f"{new['above']:.1%} | {old_inside:.1%} | {width:.1f} |")  # fmt: skip
    if bands:
        out += ["", "## Inside the range by projected points (QB, RB, WR, TE)", "",
                "Held out as above. One spread for every projection left ranges too wide under "
                "5 points and too narrow above; the spread is now fitted per band ([ADR-092]"
                "(../Decisions/ADR-092-P4-Ranges-Per-Projection-Band.md)).", "",
                "| Family | " + " | ".join(f"{b}: one spread / per band" for b in BAND_NAMES)
                + " |", "|---|" + "---|" * len(BAND_NAMES)]  # fmt: skip
        for fmt, one, per in bands:
            cells = [f"{one.get(i, float('nan')):.1%} / **{per.get(i, float('nan')):.1%}**"
                     for i in range(len(BAND_NAMES))]  # fmt: skip
            out.append(f"| {fmt} | " + " | ".join(cells) + " |")
    out += ["", "Related: [ML Evaluation Report](ML-Evaluation-Report.md) · "
            "[P4 Build Plan](P4-Build-Plan.md) · "
            "[ADR-079](../Decisions/ADR-079-P4-Ranges-Per-Scoring-Family.md)"]  # fmt: skip
    return shape_report("\n".join(out) + "\n", QUESTION, USED_FOR)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="evaluate_ml run cache")
    parser.add_argument("--test", type=int, nargs="+", default=[2022, 2023, 2024, 2025])
    parser.add_argument("--report", type=Path)
    parser.add_argument("--team-cache", type=Path, help="evaluate_team run cache (K and DEF)")
    parser.add_argument("--write", action="store_true", help=f"save ranges-{RANGES_VERSION}.json")
    args = parser.parse_args()
    seasons = sorted(args.test)
    ml = load_run(args.cache)
    borrowed = load_calibration(MODEL_VERSION)
    kept = {p: f for p, f in borrowed.positions.items() if p in KEEP_FROM_1_0_0}
    rows = []
    bands: list[tuple[str, pd.Series, pd.Series]] = []
    if args.team_cache is not None:
        team = team_graded(pd.read_pickle(args.team_cache).to_dict(), seasons)
        kept = fit_calibration(team, RANGES_VERSION, "K and DEF, half").positions
        new, old = summary(held_out(team, "half")), summary(tails(team, borrowed))
        for pos in new.index:
            g = team[team["position"] == pos]
            r = np.array([apply_range(x, pos, Calibration(RANGES_VERSION, "", kept))
                          for x in g["proj"]])  # fmt: skip
            rows.append(("every family", str(pos), new.loc[pos], float(old.loc[pos, "inside"]),
                         float(np.median(r[:, 2] - r[:, 0]))))  # fmt: skip
    families: dict[str, Calibration] = {}
    for fmt in FAMILIES:
        frame = graded(fmt, ml[fmt], seasons)
        fitted = fit_calibration(frame, RANGES_VERSION,
                                 f"{seasons[0]}-{seasons[-1]} walk-forward, {fmt}",
                                 BANDED_POSITIONS)  # fmt: skip
        families[fmt] = Calibration(RANGES_VERSION, fitted.fitted_on, {**fitted.positions, **kept})
        per_band = held_out(frame, fmt)
        one_spread = held_out(frame, fmt, banded=())
        bands.append(
            (fmt, band_coverage_held(frame, one_spread), band_coverage_held(frame, per_band))
        )
        new = summary(per_band)
        old = summary(tails(frame, borrowed))
        for pos in new.index:
            g = frame[frame["position"] == pos]
            r = np.array([apply_range(x, pos, families[fmt]) for x in g["proj"]])
            rows.append((fmt, str(pos), new.loc[pos], float(old.loc[pos, "inside"]),
                         float(np.median(r[:, 2] - r[:, 0]))))  # fmt: skip
    text = render(rows, bands)
    print(text)
    if args.report:
        args.report.write_text(text, encoding="utf-8", newline="\n")
    if args.write:
        range_file(RANGES_VERSION).write_text(
            RangeSet(RANGES_VERSION, families).to_json() + "\n", encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
