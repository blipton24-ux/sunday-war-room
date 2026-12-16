"""Kicker and defense models (P4 step 12c): labels, training, projection and storage, on the tiny
made-up league of the feature tests."""

import numpy as np
import pandas as pd
import pytest

from app.model.ml.features import TARGET_COLUMNS
from app.model.ml.targets import DEFENSE_TARGETS, KICKER_TARGETS
from app.model.ml.team import (
    expected_team_stats,
    fit_team_minor,
    label_columns,
    project_team,
    team_training_table,
    train_team,
)
from app.model.ml.team_features import build_team_features
from app.model.ml.train import from_bytes, to_bytes
from tests.unit.test_ml_team_features import data
from tests.unit.test_ml_train import TINY_GRID

# kicks 3 (0-39), 4 (40-49), 5 (50+), missed FG -1, extra point 1; defense: sack 1,
# interception 2, points-allowed tiers (14-20: +1, 21-27: 0) and yards-allowed tiers
RULES = {"espn:FG0": 3.0, "espn:FG40": 4.0, "espn:FG50": 5.0, "espn:FGM": -1.0,
         "espn:PAT": 1.0, "espn:SK@DEF": 1.0, "espn:INT@DEF": 2.0, "espn:PA14@DEF": 1.0,
         "espn:PA28@DEF": -1.0, "espn:YA299@DEF": 2.0, "espn:YA399@DEF": -1.0}  # fmt: skip


def week(season: int, w: int, position: str) -> pd.DataFrame:
    d = data()
    s = d.stats
    at = (s["season"] == season) & (s["week"] == w) & (s["position"] == position)
    return build_team_features(d, s[at][list(TARGET_COLUMNS)])


def test_label_columns_add_band_totals_and_blocks() -> None:
    raw = pd.DataFrame(
        [{"fg_made_20_29": 1.0, "fg_made_30_39": 1.0, "fg_missed_30_39": 1.0,
          "fg_made_50_59": 1.0, "def_punt_blocks": 1.0, "def_fg_blocks": 1.0}]
    )  # fmt: skip
    out = label_columns(raw).iloc[0]
    assert out["fga_0_39"] == 3.0 and out["fgm_0_39"] == 2.0
    assert out["fga_50p"] == 1.0 and out["fga_40_49"] == 0.0
    assert out["blocks"] == 2.0


def test_kicker_minor_shares_split_each_band_and_defense_rates_are_per_game() -> None:
    d = data()
    k = fit_team_minor(team_training_table(d, [2024, 2025], "K"), "K")
    # every made-up try in 0-39 is a 30-39 try
    assert k[("K", "share_30_39")] == 1.0 and k[("K", "share_0_19")] == 0.0
    assert k[("K", "share_50_59")] + k[("K", "share_60_")] == pytest.approx(1.0)
    dmin = fit_team_minor(team_training_table(d, [2024, 2025], "DEF"), "DEF")
    assert dmin[("DEF", "two_pt_returns")] == 0.0


@pytest.fixture(scope="module")
def kicker_models():
    d = data()
    return train_team(team_training_table(d, [2024, 2025], "K"), [2024, 2025], "K", TINY_GRID)


@pytest.fixture(scope="module")
def defense_models():
    d = data()
    table = team_training_table(d, [2024, 2025], "DEF")
    return train_team(table, [2024, 2025], "DEF", TINY_GRID)


def test_every_target_gets_a_model(kicker_models, defense_models) -> None:
    assert {n for _, n in kicker_models.models} == {t.name for t in KICKER_TARGETS}
    assert {n for _, n in defense_models.models} == {t.name for t in DEFENSE_TARGETS}
    assert ("DEF", "points_allowed") in defense_models.spreads


def test_a_kicker_projects_close_to_his_usual_game(kicker_models) -> None:
    # k1 makes one 0-39 try (3), misses a 40-49 try every other week (-0.5), 2 of 3 PATs (2)
    out = project_team(kicker_models, week(2025, 5, "K"), RULES).iloc[0]
    assert out["p_play"] == 1.0
    assert 3.5 < out["points"] < 5.5
    others = out["exp_fg_made_40_49"] + out["exp_fg_made_50_59"] + out["exp_fg_made_60_"]
    assert out["exp_fg_made_30_39"] == pytest.approx(out["exp_fg_made"] - others, abs=1e-9)


def test_a_kicker_who_is_out_scores_zero(kicker_models) -> None:
    f = week(2025, 5, "K").assign(injury_status="Out")
    out = project_team(kicker_models, f, RULES).iloc[0]
    assert out["points"] == 0.0 and out["p_play"] == 0.0


def test_a_defense_projects_its_tiers_over_a_spread(defense_models) -> None:
    out = project_team(defense_models, week(2025, 5, "DEF"), RULES)
    aaa = out.iloc[0]
    assert aaa["exp_def_sacks"] > 0 and aaa["exp_points_allowed"] > 0
    assert np.isfinite(out["points"]).all() and (out["p_play"] == 1.0).all()


def test_a_defense_can_score_below_zero() -> None:
    preds = pd.DataFrame({"d_points_allowed": [40.0], "d_yards_allowed": [600.0]})
    expected = expected_team_stats(preds, pd.Series(["DEF"]), {})
    assert expected.loc[0, "points_allowed"] == 40.0 and expected.loc[0, "fg_made"] == 0.0


def test_stored_models_come_back_the_same(kicker_models, defense_models) -> None:
    both = kicker_models
    both.models.update(defense_models.models)
    both.spreads.update(defense_models.spreads)
    both.minor.update(defense_models.minor)
    back = from_bytes(to_bytes(both))
    f = pd.concat([week(2025, 5, "K"), week(2025, 5, "DEF")], ignore_index=True)
    pd.testing.assert_frame_equal(project_team(both, f, RULES), project_team(back, f, RULES))


def test_team_walk_forward_projects_every_test_game_once() -> None:
    from app.model.ml.walk_forward import team_walk_forward

    d = data()
    tables = {p: team_training_table(d, [2023, 2024, 2025], p) for p in ("K", "DEF")}
    out = team_walk_forward(tables, 2023, [2025], {"x": RULES}, grid=TINY_GRID)["x"]
    test = d.stats[(d.stats["season"] == 2025) & d.stats["position"].isin(["K", "DEF"])]
    assert len(out) == len(test)
    assert not out.duplicated(["gsis_id", "season", "week"]).any()
    assert out["proj"].notna().all()


def test_one_training_holds_skill_kicker_and_defense_models() -> None:
    from app.model.ml.gate import complete_reasons
    from app.model.ml.team import train_with_team
    models = train_with_team(data(), 2024, 2026, upto=(2026, 1), grid=TINY_GRID)
    assert {"K", "DEF"} <= {p for p, _ in models.models}
    assert ("DEF", "points_allowed") in models.spreads and ("K", "share_30_39") in models.minor
    assert not [r for r in complete_reasons(models) if "K/" in r or "DEF/" in r]
