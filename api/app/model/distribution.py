"""Projection ranges (Projection Model step 6; method approved in ADR-031 #2).

From walk-forward backtest residuals, per position:
* scale(proj) = a + b * proj   (bigger projections miss by more, so the spread grows with them)
* z = (actual - proj) / scale  standardized residual; keep its empirical 10/50/90% quantiles
* floor = the 1st percentile of actual scores (not "clip at 0": DEF and QBs can go negative)
* for QB/RB/WR/TE the z quantiles are kept per projection band (under 5, 5-10, 10-15, 15+;
  ADR-092): one set for every projection let the many low projections set the spread, leaving
  ranges too wide below 5 points and too narrow above (backlog M-39)

range_q = max(floor, proj + z_q * scale(proj)). All numbers are FIT, never hand-set, and
stored with the model version that produced them.
"""

from __future__ import annotations

import json
from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.model.scoring import score_one

QUANTILES = (0.10, 0.50, 0.90)
MIN_SCALE = 1.0
BAND_EDGES = (5.0, 10.0, 15.0)  # projection bands: under 5, 5-10, 10-15, 15 and up (ADR-092)
MIN_BAND_ROWS = 200  # a thinner band keeps the position's overall quantiles
BANDED_POSITIONS = ("QB", "RB", "WR", "TE")


@dataclass(frozen=True)
class PositionFit:
    a: float
    b: float
    z10: float
    z50: float
    z90: float
    floor: float
    n: int
    band_edges: tuple[float, ...] = ()
    band_z: tuple[tuple[float, float, float], ...] = ()  # (z10, z50, z90), one per band

    def scale(self, proj: float) -> float:
        return max(MIN_SCALE, self.a + self.b * proj)

    def z(self, proj: float) -> tuple[float, float, float]:
        """The 10/50/90% standardized residuals for a projection of this size."""
        if not self.band_z:
            return (self.z10, self.z50, self.z90)
        return self.band_z[bisect_right(self.band_edges, proj)]


@dataclass(frozen=True)
class Calibration:
    model_version: str
    fitted_on: str  # e.g. "2023-2025 walk-forward, half-PPR"
    positions: dict[str, PositionFit]

    def to_json(self) -> str:
        return json.dumps(
            {
                "model_version": self.model_version,
                "fitted_on": self.fitted_on,
                "positions": {k: _fit_json(v) for k, v in sorted(self.positions.items())},
            },
            indent=2,
        )

    @classmethod
    def from_json(cls, text: str) -> Calibration:
        raw = json.loads(text)
        return cls(
            raw["model_version"],
            raw["fitted_on"],
            {k: _position_fit(v) for k, v in raw["positions"].items()},
        )


def _fit_json(fit: PositionFit) -> dict[str, object]:
    """A fit without bands keeps the original shape (no empty band fields)."""
    out = asdict(fit)
    if not fit.band_z:
        del out["band_edges"], out["band_z"]
    return out


def _position_fit(raw: dict[str, Any]) -> PositionFit:
    edges = raw.pop("band_edges", [])
    bands = raw.pop("band_z", [])
    return PositionFit(
        **raw, band_edges=tuple(edges), band_z=tuple((z[0], z[1], z[2]) for z in bands)
    )


CALIBRATION_FILE = Path(__file__).with_name("calibration.json")


def load_calibration(expected_version: str) -> Calibration:
    """The committed calibration. Fails loudly if it was fit for a different model version."""
    cal = Calibration.from_json(CALIBRATION_FILE.read_text(encoding="utf-8"))
    if cal.model_version != expected_version:
        raise RuntimeError(
            f"calibration.json is for model {cal.model_version}, code is {expected_version}: "
            "re-run the backtest (python -m app.scripts.backtest --write-calibration)"
        )
    return cal


def fit_position(proj: np.ndarray, actual: np.ndarray, edges: Sequence[float] = ()) -> PositionFit:
    """One position's fit; with `edges`, z quantiles per projection band (ADR-092)."""
    resid = actual - proj
    # Least squares of |residual| on projection: E|r| = a + b * proj.
    design = np.column_stack([np.ones_like(proj), proj])
    (a, b), *_ = np.linalg.lstsq(design, np.abs(resid), rcond=None)
    a, b = max(float(a), MIN_SCALE), max(float(b), 0.0)
    scale = np.maximum(MIN_SCALE, a + b * proj)
    z = resid / scale
    z10, z50, z90 = np.quantile(z, QUANTILES)
    band_z: list[tuple[float, float, float]] = []
    if edges:
        band = np.searchsorted(np.asarray(edges, float), proj, side="right")
        for i in range(len(edges) + 1):
            zs = z[band == i] if (band == i).sum() >= MIN_BAND_ROWS else z
            q10, q50, q90 = np.quantile(zs, QUANTILES)
            band_z.append((round(float(q10), 4), round(float(q50), 4), round(float(q90), 4)))
    return PositionFit(
        a=round(a, 4),
        b=round(b, 4),
        z10=round(float(z10), 4),
        z50=round(float(z50), 4),
        z90=round(float(z90), 4),
        floor=round(float(np.quantile(actual, 0.01)), 2),
        n=len(proj),
        band_edges=tuple(edges) if edges else (),
        band_z=tuple(band_z),
    )


def fit_calibration(
    frame: pd.DataFrame, model_version: str, fitted_on: str, banded: Sequence[str] = ()
) -> Calibration:
    """`frame`: columns position, proj, actual (one row per backtested player-week).
    Positions in `banded` get z quantiles per projection band (ADR-092)."""
    fits = {
        str(pos): fit_position(
            g["proj"].to_numpy(float),
            g["actual"].to_numpy(float),
            BAND_EDGES if pos in banded else (),
        )
        for pos, g in frame.groupby("position")
        if len(g) >= 50
    }
    return Calibration(model_version, fitted_on, fits)


# --------------------------------------------------------------------------- scoring families
# Ranges are fit per scoring family (ADR-079): points for one catch in each family's reference
# rules. A league uses the family nearest its own points per catch.
FAMILIES: dict[str, float] = {"standard": 0.0, "half": 0.5, "full": 1.0}


def points_per_catch(rules: Mapping[str, float]) -> float:
    """What one catch for no yards scores a receiver under `rules` (any platform's keys)."""
    return score_one({"receptions": 1.0}, "WR", rules) - score_one({}, "WR", rules)


def scoring_family(rules: Mapping[str, float]) -> str:
    """The family ("standard", "half" or "full") whose ranges a league with `rules` uses."""
    ppc = points_per_catch(rules)
    if ppc <= 0.25:
        return "standard"
    elif ppc > 0.75:
        return "full"
    else:
        return "half"


@dataclass(frozen=True)
class RangeSet:
    """One calibration per scoring family, for one model version (ADR-079)."""

    model_version: str
    families: dict[str, Calibration]

    def for_rules(self, rules: Mapping[str, float]) -> Calibration:
        return self.families[scoring_family(rules)]

    def to_json(self) -> str:
        return json.dumps(
            {
                "model_version": self.model_version,
                "families": {
                    name: json.loads(cal.to_json()) for name, cal in sorted(self.families.items())
                },
            },
            indent=2,
        )

    @classmethod
    def from_json(cls, text: str) -> RangeSet:
        raw = json.loads(text)
        return cls(
            raw["model_version"],
            {name: Calibration.from_json(json.dumps(c)) for name, c in raw["families"].items()},
        )


def range_file(model_version: str) -> Path:
    return CALIBRATION_FILE.with_name(f"ranges-{model_version}.json")


def load_ranges(model_version: str) -> RangeSet:
    """The committed per-family ranges for `model_version`; fails loudly if missing or stale."""
    rs = RangeSet.from_json(range_file(model_version).read_text(encoding="utf-8"))
    if rs.model_version != model_version or set(rs.families) != set(FAMILIES):
        raise RuntimeError(f"{range_file(model_version).name} does not hold model "
                           f"{model_version}'s ranges for {sorted(FAMILIES)}")  # fmt: skip
    return rs


def apply_range(proj: float, position: str, cal: Calibration) -> tuple[float, float, float]:
    fit = cal.positions.get(position)
    if fit is None:  # e.g. kickers in a backtest without enough rows: honest wide range
        return (round(max(0.0, proj * 0.4), 2), round(proj, 2), round(proj * 1.6 + 2, 2))
    if proj == 0.0:  # out / bye: nothing to spread
        return (0.0, 0.0, 0.0)
    s = fit.scale(proj)
    p10, p50, p90 = (max(fit.floor, proj + z * s) for z in fit.z(proj))
    return (round(p10, 2), round(p50, 2), round(p90, 2))


def sample(
    p10: np.ndarray,
    p50: np.ndarray,
    p90: np.ndarray,
    floor: np.ndarray,
    draws: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Draws for many players at once: a split normal through (p10, p50, p90), floored.

    Returns shape (draws, players). Below the median the spread is (p50-p10)/1.2816, above it
    (p90-p50)/1.2816, so skewed ranges (boom-or-bust) are reproduced.
    """
    z = rng.standard_normal((draws, len(p50)))
    lo = (p50 - p10) / 1.2816
    hi = (p90 - p50) / 1.2816
    x = p50 + np.where(z < 0, z * lo, z * hi)
    out: np.ndarray = np.maximum(x, floor)
    return out
