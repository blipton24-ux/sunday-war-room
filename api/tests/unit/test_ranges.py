"""Ranges per scoring family (ADR-079): which family a league uses, and the stored range sets."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.model import distribution as dist
from app.model.distribution import (
    RangeSet,
    apply_range,
    fit_calibration,
    points_per_catch,
    scoring_family,
)
from app.model.scoring import REFERENCE_RULES
from app.scripts.fit_ranges import held_out, summary

HALF = REFERENCE_RULES
FULL = {**REFERENCE_RULES, "rec": 1.0}
STANDARD = {**REFERENCE_RULES, "rec": 0.0}


def test_points_per_catch_reads_any_platforms_rules() -> None:
    assert points_per_catch(HALF) == pytest.approx(0.5)
    assert points_per_catch(STANDARD) == pytest.approx(0.0)
    # ESPN keys, with a tight-end premium that must not move a receiver's value
    assert points_per_catch({"espn:REC": 1.0, "espn:REY": 0.1, "espn:REC@TE": 1.5}) == 1.0


@pytest.mark.parametrize(
    ("per_catch", "family"),
    [(0.0, "standard"), (0.1, "standard"), (0.5, "half"), (0.4, "half"), (0.6, "half"),
     (1.0, "full"), (0.9, "full"), (1.5, "full"), (-0.5, "standard")],
)  # fmt: skip
def test_a_league_uses_the_nearest_family(per_catch: float, family: str) -> None:
    assert scoring_family({**REFERENCE_RULES, "rec": per_catch}) == family


def frame(n: int = 4000, spread: float = 4.0, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    proj = rng.uniform(5, 20, n)
    return pd.DataFrame({"position": "WR", "season": np.repeat([2022, 2023, 2024, 2025], n // 4),
                         "proj": proj, "actual": proj + rng.normal(0, spread, n)})  # fmt: skip


def test_range_sets_round_trip_and_pick_by_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wide = fit_calibration(frame(spread=6.0), "2.0.0", "full")
    narrow = fit_calibration(frame(spread=3.0), "2.0.0", "standard")
    rs = RangeSet("2.0.0", {"standard": narrow, "half": narrow, "full": wide})
    monkeypatch.setattr(dist, "CALIBRATION_FILE", tmp_path / "calibration.json")
    dist.range_file("2.0.0").write_text(rs.to_json(), encoding="utf-8")
    back = dist.load_ranges("2.0.0")
    assert back == rs
    lo_full, _, hi_full = apply_range(12.0, "WR", back.for_rules(FULL))
    lo_std, _, hi_std = apply_range(12.0, "WR", back.for_rules(STANDARD))
    assert hi_full - lo_full > hi_std - lo_std  # full PPR's ranges are the wider fit
    # a file saved for another version, or missing a family, is refused
    stale = RangeSet("2.0.0", {"half": narrow}).to_json()
    dist.range_file("9.9.9").write_text(stale, encoding="utf-8")
    with pytest.raises(RuntimeError):
        dist.load_ranges("9.9.9")


def test_held_out_coverage_is_near_eighty_percent_on_steady_misses() -> None:
    s = summary(held_out(frame(n=8000), "half")).loc["WR"]
    assert s["inside"] == pytest.approx(0.80, abs=0.03)
    assert s["below"] == pytest.approx(0.10, abs=0.03) and s["above"] == pytest.approx(
        0.10, abs=0.03
    )
