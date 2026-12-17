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


# --------------------------------------------------------------------------- projection bands
def _two_kinds_of_player(rng: np.random.Generator) -> pd.DataFrame:
    """Many quiet backups (projected 2, small misses) and fewer starters (projected 12, misses
    that are large for the shared spread line): one set of quantiles fits neither."""
    low = pd.DataFrame({"proj": 2.0, "actual": 2.0 + rng.normal(0, 1.0, 3000)})
    high = pd.DataFrame({"proj": 12.0, "actual": 12.0 + rng.normal(0, 8.0, 600)})
    return pd.concat([low, high], ignore_index=True).assign(position="WR")


def _inside(frame: pd.DataFrame, cal: dist.Calibration) -> pd.Series:
    r = np.array([apply_range(p, "WR", cal) for p in frame["proj"]])
    return pd.Series((frame["actual"] >= r[:, 0]) & (frame["actual"] <= r[:, 2]))


def test_bands_give_each_projection_size_its_own_spread() -> None:
    """ADR-092: with one set the starters' range is too narrow; per band both hold about 80%."""
    rng = np.random.default_rng(7)
    train, test = _two_kinds_of_player(rng), _two_kinds_of_player(rng)
    one = fit_calibration(train, "t", "x")
    per = fit_calibration(train, "t", "x", banded=("WR",))
    starters = test["proj"] > 10
    assert _inside(test[starters], one).mean() < 0.72
    assert _inside(test[starters], per).mean() == pytest.approx(0.8, abs=0.04)
    assert _inside(test[~starters], per).mean() == pytest.approx(0.8, abs=0.03)


def test_a_thin_band_keeps_the_overall_quantiles() -> None:
    rng = np.random.default_rng(3)
    frame = _two_kinds_of_player(rng)
    fit = fit_calibration(frame, "t", "x", banded=("WR",)).positions["WR"]
    assert fit.band_edges == dist.BAND_EDGES and len(fit.band_z) == 4
    assert fit.band_z[1] == (fit.z10, fit.z50, fit.z90)  # 5-10: no rows, overall quantiles
    assert fit.z(12.0) == fit.band_z[2] and fit.z(4.9) == fit.band_z[0]


def test_band_fits_round_trip_and_unbanded_files_keep_their_shape() -> None:
    rng = np.random.default_rng(5)
    banded = fit_calibration(_two_kinds_of_player(rng), "t", "x", banded=("WR",))
    assert dist.Calibration.from_json(banded.to_json()) == banded
    plain = fit_calibration(_two_kinds_of_player(rng), "t", "x")
    assert "band_z" not in plain.to_json()
    assert dist.Calibration.from_json(plain.to_json()) == plain


def test_the_shipped_ranges_are_banded_for_skill_positions_only() -> None:
    for cal in dist.load_ranges("2.1.0").families.values():
        for pos, fit in cal.positions.items():
            assert bool(fit.band_z) == (pos in dist.BANDED_POSITIONS), pos
