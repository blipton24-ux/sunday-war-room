"""The Tuesday gate: may a new training replace the live one? (P4 step 10b, ADR-076.)

Pure functions over numbers already computed, so every rule is tested on its own:
1. complete: every position's models and the fitted rates are present;
2. held-back scores: compared only when both trainings held back the same season (scores on
   different seasons are not comparable); lower is better;
3. no sudden shift: each position's average projection for the latest week played moves at
   most SHIFT_LIMIT from the live training's, or FIRST_SHIFT_LIMIT from model 1.0.0's when
   nothing is live yet (owner, 2026-11-30: the two methods legitimately differ more).
Each failing check adds a plain reason; the training goes live only with no reasons.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from app.model.ml.features import SKILL
from app.model.ml.targets import BY_POSITION
from app.model.ml.train import ModelSet

HOLDOUT_MEAN_LIMIT = 0.02  # the models' average held-back score may be at most 2% worse
HOLDOUT_ONE_LIMIT = 0.10  # and no single model more than 10% worse
SHIFT_LIMIT = 0.10
FIRST_SHIFT_LIMIT = 0.25


@dataclass(frozen=True)
class Verdict:
    passed: bool
    reasons: tuple[str, ...]
    details: dict[str, Any] = field(default_factory=dict)


def complete_reasons(models: ModelSet) -> list[str]:
    expected = {(p, t.name) for p in (*SKILL, "K", "DEF") for t in BY_POSITION[p]}
    reasons = []
    missing = sorted(f"{p}/{t}" for p, t in expected - set(models.models))
    if missing:
        reasons.append(f"missing models: {', '.join(missing)}")
    fitted = {"minor-stat rates": models.minor, "spreads": models.spreads, "trims": models.trim,
              "chance-to-play rates": models.play_rates}  # fmt: skip
    for name, part in fitted.items():
        if not part:
            reasons.append(f"no {name}")
    return reasons


def holdout_reasons(new: Mapping[str, float], live: Mapping[str, float]) -> list[str]:
    """Held-back scores, one per model ("QB/targets" -> score, lower is better), for the
    candidate and the live training. A reason if their average relative change is above
    HOLDOUT_MEAN_LIMIT, or any one model's is above HOLDOUT_ONE_LIMIT."""
    shared = [k for k in new if k in live and live[k] > 0]
    change = {k: new[k] / live[k] - 1.0 for k in shared}
    if not change:
        return []  # nothing shared to compare
    reasons = []
    average_change = sum(change.values()) / len(change)
    if average_change > HOLDOUT_MEAN_LIMIT:
        reasons.append(
            f"held-back scores {average_change:+.1%} worse on average than the live training's "
            f"(limit {HOLDOUT_MEAN_LIMIT:.0%})"
        )
    for k, v in change.items():
        if v > HOLDOUT_ONE_LIMIT:
            reasons.append(
                f"model {k}: held-back score {v:+.1%} worse than the live training's "
                f"(limit {HOLDOUT_ONE_LIMIT:.0%})"
            )
    return reasons


def shift_reasons(
    new_avg: Mapping[str, float], ref_avg: Mapping[str, float], limit: float, against: str
) -> list[str]:
    """Average projected points per position, candidate against the reference."""
    reasons = []
    for pos in sorted(set(new_avg) & set(ref_avg)):
        ref = ref_avg[pos]
        if ref > 0 and abs(new_avg[pos] / ref - 1.0) > limit:
            change = new_avg[pos] / ref - 1.0
            reasons.append(
                f"{pos} average projection {new_avg[pos]:.2f} against {against}'s {ref:.2f} "
                f"({change:+.0%}, limit {limit:.0%})"
            )
    return reasons


def decide(
    models: ModelSet,
    *,
    holdout: Mapping[str, float],
    live_holdout: Mapping[str, float] | None,
    new_avg: Mapping[str, float],
    ref_avg: Mapping[str, float],
    first: bool,
) -> Verdict:
    """`live_holdout` is None when nothing is live or the held-back seasons differ (skipped);
    `first`: nothing is live, so `ref_avg` is model 1.0.0's."""
    reasons = complete_reasons(models)
    if live_holdout is not None:
        reasons += holdout_reasons(holdout, live_holdout)
    limit, against = (
        (FIRST_SHIFT_LIMIT, "model 1.0.0") if first else (SHIFT_LIMIT, "the live training")
    )
    reasons += shift_reasons(new_avg, ref_avg, limit, against)
    details = {
        "compared_with": against,
        "holdout_checked": live_holdout is not None,
        "averages": {"candidate": dict(new_avg), "reference": dict(ref_avg)},
    }
    return Verdict(not reasons, tuple(reasons), details)
