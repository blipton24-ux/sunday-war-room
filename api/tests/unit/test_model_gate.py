"""The Tuesday gate's rules (P4 step 10b, ADR-076), on hand-made numbers."""

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from app.jobs.nfl_jobs import is_retrain_day
from app.model.ml import gate
from app.model.ml.features import SKILL
from app.model.ml.targets import BY_POSITION
from app.model.ml.train import ModelSet
from app.services import alerts


def full_set() -> ModelSet:
    models = {(p, t.name): object() for p in (*SKILL, "K", "DEF") for t in BY_POSITION[p]}
    return ModelSet(models=models, minor={("WR", "fumbles"): 0.01},  # type: ignore[arg-type]
                    spreads={("WR", "receptions"): (1.0, 1.0)}, trim={"WR": 0.95},
                    play_rates={("WR", "questionable", True, ""): 0.7})  # fmt: skip


def test_a_complete_training_has_every_model_and_every_fitted_rate() -> None:
    assert gate.complete_reasons(full_set()) == []
    broken = full_set()
    del broken.models[("WR", "targets")]
    broken.trim = {}
    assert gate.complete_reasons(broken) == ["missing models: WR/targets", "no trims"]


def test_held_back_scores_average_and_single_model_limits() -> None:
    live = {"QB/a": 1.0, "QB/b": 1.0, "QB/c": 1.0, "QB/d": 1.0}
    assert gate.holdout_reasons(live, live) == []
    assert gate.holdout_reasons({k: 0.9 for k in live}, live) == []  # better is fine
    # one model 7% worse: average +1.75%, under the limit, and under 10% on its own (never test
    # exactly on a limit: 1.08 / 1.0 - 1.0 is 0.08000000000000007 in floating point)
    assert gate.holdout_reasons({**live, "QB/a": 1.07}, live) == []
    assert gate.holdout_reasons({"QB/a": 1.0}, {"RB/b": 1.0}) == []  # nothing shared
    # average +3%: too much
    assert len(gate.holdout_reasons({k: 1.03 for k in live}, live)) == 1
    # one model 12% worse, average +3%: two reasons, and the model is named
    reasons = gate.holdout_reasons({**live, "QB/a": 1.12}, live)
    assert len(reasons) == 2 and any("QB/a" in r for r in reasons)


def test_a_sudden_shift_in_a_positions_average_is_caught() -> None:
    ref = {"QB": 16.0, "WR": 9.0}
    assert gate.shift_reasons({"QB": 17.0, "WR": 9.5}, ref, 0.10, "the live training") == []
    (reason,) = gate.shift_reasons({"QB": 16.0, "WR": 4.5}, ref, 0.10, "the live training")
    assert reason.startswith("WR average projection 4.50") and "-50%" in reason


def test_the_first_training_is_compared_with_1_0_0_more_loosely() -> None:
    ref = {"WR": 10.0}
    common: dict[str, Any] = {"holdout": {}, "live_holdout": None, "ref_avg": ref}
    assert gate.decide(full_set(), new_avg={"WR": 12.0}, first=True, **common).passed  # +20%
    later = gate.decide(full_set(), new_avg={"WR": 12.0}, first=False, **common)
    assert not later.passed and later.details["compared_with"] == "the live training"
    assert not gate.decide(full_set(), new_avg={"WR": 13.0}, first=True, **common).passed


def test_the_retrain_runs_after_tuesdays_refresh() -> None:
    assert is_retrain_day(datetime(2026, 12, 1, 10, 5, tzinfo=UTC))  # a Tuesday
    assert not is_retrain_day(datetime(2026, 12, 2, 10, 5, tzinfo=UTC))


async def test_an_alert_is_logged_without_settings_and_emailed_with_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "resend_api_key", "")
    assert await alerts.alert_owner("subject", "text") is False
    sent: list[dict[str, Any]] = []

    async def post(self: httpx.AsyncClient, url: str, **kw: Any) -> httpx.Response:
        sent.append({"url": url, **kw})
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(settings, "resend_api_key", "re_test")
    monkeypatch.setattr(settings, "owner_alert_email", "owner@example.com")
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    assert await alerts.alert_owner("Training 7 not promoted", "reasons") is True
    assert sent[0]["json"]["to"] == ["owner@example.com"]
    assert sent[0]["headers"]["Authorization"] == "Bearer re_test"


def test_a_training_without_kicker_or_defense_models_is_incomplete() -> None:
    no_kickers = full_set()
    no_kickers.models = {k: v for k, v in no_kickers.models.items() if k[0] != "K"}
    (reason,) = gate.complete_reasons(no_kickers)
    assert reason.startswith("missing models: K/")
