"""The ML model carried across the remaining schedule (P4 step 13a), on the tiny made-up league."""

import pandas as pd

from app.model.ml.rest_of_season import known_at, ml_rest_of_season
from app.model.ml.team import train_with_team
from app.model.rest_of_season import Horizon
from tests.unit.test_ml_team import RULES
from tests.unit.test_ml_team_features import data
from tests.unit.test_ml_train import TINY_GRID


def test_known_at_keeps_the_schedule_but_not_what_happened_later() -> None:
    d = data()
    k = known_at(d, 2025, 6)
    assert k.stats["week"].where(k.stats["season"] == 2025).max() == 5
    later = k.games[(k.games["season"] == 2025) & (k.games["week"] >= 6)]
    assert len(later) == len(d.games[(d.games["season"] == 2025) & (d.games["week"] >= 6)])
    assert later["home_score"].isna().all()
    assert later[later["week"] > 6]["spread_line"].isna().all()


def test_every_remaining_week_is_projected_byes_give_zero_and_weights_count() -> None:
    d = data()
    models = train_with_team(d, 2023, 2025, upto=(2025, 4), grid=TINY_GRID)
    s = d.stats
    players = s[(s["season"] == 2025) & (s["week"] == 3)].drop_duplicates("gsis_id")
    targets = players[["gsis_id", "position", "team"]].reset_index(drop=True)
    weeks = (4, 5, 6)
    games = d.games[(d.games["season"] == 2025) & d.games["week"].isin(weeks)]
    schedule = {w: {**dict(zip(g["home"], g["away"], strict=True)),
                    **dict(zip(g["away"], g["home"], strict=True))}
                for w, g in games.groupby("week")}  # fmt: skip
    schedule[5] = {}  # nobody plays week 5 here: a bye for everyone
    horizon = Horizon(weeks, {4: 1.0, 5: 1.0, 6: 1.5}, frozenset({6}))
    out = ml_rest_of_season(models, d, targets, 2025, horizon, schedule, RULES)
    assert len(out) == len(targets) and (out["games"] == 2).all()
    for r in out.to_dict("records"):
        by_week = {w["week"]: w for w in r["weekly"]}
        assert by_week[5]["points"] == 0.0 and by_week[5]["opponent"] is None
        total = sum(w["points"] * w["weight"] for w in r["weekly"])
        assert abs(total - r["ros_points"]) < 0.05
    assert (out["ros_points"] > 0).any()


def test_the_same_inputs_give_the_same_value_whatever_the_data_after_the_start() -> None:
    d = data()
    models = train_with_team(d, 2023, 2025, upto=(2025, 4), grid=TINY_GRID)
    s = d.stats
    targets = (
        s[(s["season"] == 2025) & (s["week"] == 3)]
        .drop_duplicates("gsis_id")[["gsis_id", "position", "team"]]
        .reset_index(drop=True)
    )
    games = d.games[(d.games["season"] == 2025) & (d.games["week"] == 6)]
    schedule = {6: {**dict(zip(games["home"], games["away"], strict=True)),
                    **dict(zip(games["away"], games["home"], strict=True))}}  # fmt: skip
    a = ml_rest_of_season(models, d, targets, 2025, Horizon((4, 5, 6), {4: 0.0, 5: 0.0, 6: 1.0},
                          frozenset()), {**schedule, 4: {}, 5: {}}, RULES)  # fmt: skip
    # changing every stat from week 4 on changes nothing: they are not known at week 4
    d2 = data()
    late = (d2.stats["season"] == 2025) & (d2.stats["week"] >= 4)
    d2.stats.loc[late, d2.stats.select_dtypes("number").columns.drop(["season", "week"])] = 99.0
    b = ml_rest_of_season(models, d2, targets, 2025, Horizon((4, 5, 6), {4: 0.0, 5: 0.0, 6: 1.0},
                          frozenset()), {**schedule, 4: {}, 5: {}}, RULES)  # fmt: skip
    pd.testing.assert_series_equal(a["ros_points"], b["ros_points"])
    assert (a["ros_points"] > 0).any()
