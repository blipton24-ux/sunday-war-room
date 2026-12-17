"""P4 step 9: explanations against his usual (ADR-080, ADR-084): every input in one category, the
fair split adds up exactly, the reasons come with true facts, and a player with no recent games
starts from the position average."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.model.ml import explain as ex
from app.model.ml.explain import (
    CATEGORIES,
    FactContext,
    category_of,
    explain,
    fact,
    shapley,
)
from app.model.ml.project import project
from app.model.ml.train import ModelSet, train_all
from tests.unit.test_ml_train import TINY_GRID, table

FULL_PPR = {"rec": 1.0, "rec_yd": 0.1, "rec_td": 6.0, "rush_yd": 0.1, "rush_td": 6.0}


# --------------------------------------------------------------------------- categories
@pytest.mark.parametrize(
    ("column", "category"),
    [
        ("recent_target_share", "role"),
        ("season_carries_pg", "role"),
        ("recent_snap_share", "role"),
        ("target_share_trend", "role"),
        ("recent_catch_rate", "efficiency"),
        ("season_yards_per_carry", "efficiency"),
        ("recent_sack_rate", "efficiency"),
        ("team_pass_rate_recent", "team"),
        ("opp_receiving_yards_pg_season", "matchup"),
        ("opp_int_rate_recent", "matchup"),
        ("home", "matchup"),
        ("rest_days", "matchup"),
        ("implied_team", "vegas"),
        ("spread", "vegas"),
        ("out_teammate_share", "teammates"),
        ("report_status", "injury"),
        ("depth_tier", "injury"),
        ("last_target_share", "history"),
        ("recent_games", "history"),
        ("draft_pick", "history"),
        ("early_season", "history"),
    ],
)
def test_every_kind_of_input_has_its_category(column: str, category: str) -> None:
    assert category_of(column) == category


def test_an_input_nobody_placed_is_an_error_not_a_silent_guess() -> None:
    with pytest.raises(KeyError, match="weather_wind"):
        category_of("weather_wind")


def test_every_input_the_feature_table_builds_has_a_category() -> None:
    """The 119 live inputs (P4 step 4) all map: a new feature has to be placed on purpose."""
    from app.model.ml import features as f

    names = [
        *(f"{w}_{s}" for w in f.WINDOWS for s in (
            "target_share", "carry_share", "attempt_share", "air_share", "snap_share",
            "targets", "carries", "attempts", "targets_pg", "carries_pg", "attempts_pg", "games",
            "catch_rate", "completion_rate", "yards_per_target", "yards_per_catch",
            "yards_per_carry", "yards_per_attempt", "rec_td_rate", "rush_td_rate",
            "pass_td_rate", "int_rate", "sack_rate")),
        "carry_share_trend", "snap_share_trend", "target_share_trend",
        *(f"team_{s}_{w}" for s in ("pass_rate", "plays_pg", "points_pg")
          for w in ("recent", "season")),
        *(f"opp_{s}_pg_{w}" for s in f.ALLOWED_BY_POSITION for w in ("recent", "season")),
        *(f"opp_{s}_{w}" for s in ("passing_yards_pg", "pass_td_rate", "int_rate", "sack_rate")
          for w in ("recent", "season")),
        "home", "dome", "rest_days", "implied_team", "implied_opponent", "spread", "total",
        "out_teammate_share", "report_status", "practice_status", "on_reserve",
        "back_from_reserve", "depth_tier", "weeks_since_last_game", "age", "draft_pick",
        "draft_round", "undrafted", "years_in_league", "week_of_season", "early_season",
    ]  # fmt: skip
    assert {category_of(n) for n in names} == set(CATEGORIES)


# --------------------------------------------------------------------------- the fair split
def test_the_fair_split_adds_up_and_splits_an_overlap_evenly() -> None:
    n = len(CATEGORIES)
    rng = np.random.default_rng(1)
    values = rng.normal(size=(3, 2**n))
    effects = shapley(values)
    assert effects.sum(1) == pytest.approx(values[:, -1] - values[:, 0])
    # the targets-times-rate example: role 10 -> 12 targets, matchup 1.0 -> 1.2 points a target
    targets = np.where(np.arange(2**n) & 1, 12.0, 10.0)
    rate = np.where(np.arange(2**n) & 2, 1.2, 1.0)
    split = shapley((targets * rate)[None, :])[0]
    assert split[0] == pytest.approx(2.2) and split[1] == pytest.approx(2.2)
    assert split[2:] == pytest.approx(0.0)


# --------------------------------------------------------------------------- facts
def ctx(row: dict, usual: dict | None = None, rank: tuple[int, int] | None = None) -> FactContext:
    return FactContext({"position": "WR", "opponent": "CHI", **row}, usual or {},
                       lambda col, opp: rank)  # fmt: skip


@pytest.mark.parametrize(
    ("column", "row", "usual", "rank", "text"),
    [
        (
            "recent_target_share",
            {"recent_target_share": 0.26},
            {"recent_target_share": 0.22},
            None,
            "26% of targets lately (usually 22%)",
        ),
        (
            "season_catch_rate",
            {"season_catch_rate": 0.61},
            {"season_catch_rate": 0.68},
            None,
            "catching 61% of targets this season (usually 68%)",
        ),
        (
            "team_plays_pg_recent",
            {"team_plays_pg_recent": 66.0},
            {"team_plays_pg_recent": 61.0},
            None,
            "66 team plays a game lately (usually 61)",
        ),
        (
            "implied_team",
            {"implied_team": 27.2},
            {"implied_team": 23.4},
            None,
            "team projected to score 27 (usually 23)",
        ),
        ("spread", {"spread": -3.5}, {}, None, "team underdog by 3.5"),
        (
            "opp_receiving_yards_pg_season",
            {},
            {},
            (3, 28),
            "CHI allows the 3rd-most receiving yards to WRs this season (of 28 defenses this week)",
        ),
        (
            "opp_receiving_yards_pg_recent",
            {},
            {},
            (1, 28),
            "CHI allows the most receiving yards to WRs lately (of 28 defenses this week)",
        ),
        (
            "opp_int_rate_season",
            {},
            {},
            (27, 28),
            "CHI allows the 2nd-lowest interception rate this season (of 28 defenses this week)",
        ),
        (
            "out_teammate_share",
            {"out_teammate_share": 0.3},
            {},
            None,
            "teammates with 30% of the team's chances are out",
        ),
        (
            "depth_tier",
            {"depth_tier": 2.0},
            {"depth_tier": 1.0},
            None,
            "No. 2 on the depth chart (usually No. 1)",
        ),
        ("practice_status", {"practice_status": 2.0}, {}, None, "last practice: limited"),
        ("draft_pick", {"draft_pick": 12.0}, {}, None, None),  # history: the general wording
    ],
)
def test_facts_are_true_sentences(
    column: str, row: dict, usual: dict, rank: tuple[int, int] | None, text: str | None
) -> None:
    assert fact(column, ctx(row, usual, rank)) == text


# --------------------------------------------------------------------------- the whole thing
@pytest.fixture(scope="module")
def models() -> ModelSet:
    t = table()
    t.features["recent_snap_share"] = t.features.pop("noise")  # every input needs a category
    return train_all(t, [2019, 2020, 2021], positions=("WR",), grid=TINY_GRID)


def wr_rows(shares: list[float]) -> pd.DataFrame:
    rows = table().features
    base = rows[rows["position"] == "WR"].head(len(shares)).drop(columns=["noise"]).copy()
    base["recent_snap_share"] = 0.0
    base["season_target_share"] = shares
    return base.reset_index(drop=True)


@pytest.fixture
def simple_strength(monkeypatch: pytest.MonkeyPatch) -> None:
    """The display thresholds are tested on their own; here every effect is shown."""
    monkeypatch.setattr(ex, "strength", lambda effect, usual: int(np.sign(round(effect, 6))))


def test_usual_plus_the_fair_split_is_the_projection(
    models: ModelSet, simple_strength: None
) -> None:
    now = wr_rows([0.28, 0.05])
    history = wr_rows([0.10, 0.10, 0.10, 0.20, 0.20])
    owner = np.array([0, 0, 0, 1, 1])
    points = project(models, now, FULL_PPR)["points"].to_numpy()
    factors = explain(models, now, history, owner, FULL_PPR)
    for row, pts in zip(factors, points, strict=True):
        assert row[0]["name"] == "usual" and row[0]["note"] == "His last 5 games"
        assert row[0]["value"] + sum(f["effect"] for f in row[1:]) == pytest.approx(pts, abs=0.05)
        efforts = [abs(f["effect"]) for f in row[1:]]
        assert efforts == sorted(efforts, reverse=True)  # strongest first
    role = next(f for f in factors[0] if f["name"] == "role")
    assert role["value"] == 1 and role["effect"] > 0  # 28% of targets against a usual 10%
    assert next(f for f in factors[1] if f["name"] == "role")["value"] == -1


def test_no_recent_games_starts_from_the_position_average(
    models: ModelSet, simple_strength: None
) -> None:
    now = wr_rows([0.2])
    factors = explain(models, now, now.iloc[:0], np.zeros(0, dtype=int), FULL_PPR)[0]
    assert (
        factors[0]["name"] == "average" and factors[0]["note"] == "An average WR: no recent games"
    )
    total = factors[0]["value"] + sum(f["effect"] for f in factors[1:])
    assert total == pytest.approx(project(models, now, FULL_PPR)["points"].iloc[0], abs=0.05)


def test_a_listed_player_s_injury_reason_names_his_status(
    models: ModelSet, simple_strength: None
) -> None:
    now = wr_rows([0.2]).assign(injury_status="Questionable")
    models.trim = {"WR": 0.8}
    try:
        factors = explain(models, now, wr_rows([0.2]), np.array([0]), FULL_PPR)[0]
    finally:
        models.trim = {}
    injury = next(f for f in factors if f["name"] == "injury")
    assert injury["effect"] < 0 and injury["note"] == "Listed Questionable"


def test_a_missing_line_and_a_change_of_setting_are_said_plainly() -> None:
    assert fact("implied_team", ctx({"implied_team": float("nan")})) == (
        "no scoring outlook for this game yet"
    )
    assert fact("dome", ctx({"dome": 0.0}, {"dome": 0.8})) == "outdoors (usually indoors)"
    assert fact("home", ctx({"home": 1.0}, {"home": 0.6})) == "home game"
    assert fact("recent_target_share", ctx({"recent_target_share": 0.261},
                                            {"recent_target_share": 0.259})) is None  # fmt: skip


def test_a_fact_that_moved_against_the_arrow_is_not_shown() -> None:
    from app.model.ml.explain import agrees

    scoring = ctx({"team_points_pg_recent": 43.0}, {"team_points_pg_recent": 31.0})
    assert agrees("team_points_pg_recent", scoring, effect=0.7)
    assert not agrees("team_points_pg_recent", scoring, effect=-0.7)
    picks = ctx({"recent_int_rate": 0.04}, {"recent_int_rate": 0.02})
    assert agrees("recent_int_rate", picks, effect=-0.5)  # more interceptions: down is right
    assert agrees("opp_receiving_yards_pg_season", ctx({}, rank=(3, 28)), effect=0.4)
    assert not agrees("opp_receiving_yards_pg_season", ctx({}, rank=(3, 28)), effect=-0.4)


def test_a_player_ruled_out_shows_only_why(models: ModelSet, simple_strength: None) -> None:
    now = wr_rows([0.28]).assign(injury_status="IR")
    factors = explain(models, now, wr_rows([0.1]), np.array([0]), FULL_PPR)[0]
    assert [f["name"] for f in factors] == ["usual", "injury"]
    assert factors[1]["note"] == "Listed IR" and factors[1]["value"] == -2
    assert factors[0]["value"] + factors[1]["effect"] == pytest.approx(0.0, abs=0.01)


@pytest.mark.parametrize(
    ("effect", "usual", "arrow"),
    [
        (0.2, 4.0, 0),  # under 0.3 points: never shown, however small his usual
        (0.5, 20.0, 0),  # 2.5% of a star's usual
        (0.5, 6.0, 1),  # 8% of a flex's usual
        (-1.2, 6.0, -2),  # 20% down
        (2.0, 18.0, 1),  # 11%
        (3.0, 18.0, 2),  # 17%
        (1.0, 0.0, 0),  # no usual to compare with
    ],
)
def test_strength_is_relative_to_his_usual(effect: float, usual: float, arrow: int) -> None:
    assert ex.strength(effect, usual) == arrow


def test_an_estimated_line_says_so() -> None:
    row = {"implied_team": 22.4, "line_estimated": 1.0, "spread": -0.6}
    assert fact("implied_team", ctx(row, {"implied_team": 25.0})) == (
        "team projected to score 22 (our estimate: no line posted yet)"
    )
    assert fact("spread", ctx(row)) == "team underdog by 0.6 (our estimate: no line posted yet)"


# --------------------------------------------------------------------------- kickers, defenses
def test_every_kicker_and_defense_input_has_a_category() -> None:
    """ADR-088: the inputs `build_team_features` makes for real kickers and defenses all map."""
    from app.model.ml.team_features import build_team_features
    from app.model.ml.train import feature_columns
    from tests.unit.test_ml_team_features import data, targets

    d = data()
    cols = feature_columns(build_team_features(d, targets(d, 2025, 5)))
    cats = {c: category_of(c) for c in cols}
    assert cats["k_fga_40_49_pg_recent"] == "role" and cats["k_pat_pg_season"] == "role"
    assert cats["k_make_50p_recent"] == "efficiency" and cats["k_fga_0_39_season"] == "efficiency"
    assert cats["def_sacks_pg_recent"] == "role" and cats["opp_off_points_pg_season"] == "matchup"
    assert cats["team_fga_0_39_pg_recent"] == "team" and cats["k_games"] == "history"


@pytest.mark.parametrize(
    ("column", "row", "usual", "text"),
    [
        ("k_make_40_49_recent", {"position": "K", "k_make_40_49_recent": 0.9}, 0.75,
         "making 90% from 40-49 yards lately (usually 75%)"),
        ("k_fga_50p_pg_season", {"position": "K", "k_fga_50p_pg_season": 0.8}, None,
         "0.8 field-goal tries a game from 50+ yards this season"),
        ("team_pat_pg_recent", {"position": "K", "team_pat_pg_recent": 4.0}, 3.4,
         "the offense sets up 4.0 extra-point tries a game lately (usually 3.4)"),
        ("def_sacks_pg_recent", {"position": "DEF", "def_sacks_pg_recent": 3.4}, 2.1,
         "3.4 sacks a game lately (usually 2.1)"),
        ("def_points_allowed_pg_season", {"position": "DEF", "def_points_allowed_pg_season": 17.2},
         22.0, "allowing 17 points a game this season (usually 22)"),
        ("opp_off_giveaways_pg_recent", {"position": "DEF", "opponent": "MIA",
                                         "opp_off_giveaways_pg_recent": 2.0}, 1.2,
         "MIA turns it over 2.0 times a game lately (its recent opponents: 1.2)"),
    ],
)  # fmt: skip
def test_kicker_and_defense_facts(column: str, row: dict, usual: float | None, text: str) -> None:
    assert fact(column, ctx(row, {} if usual is None else {column: usual})) == text


def test_a_defense_fact_points_the_right_way() -> None:
    # allowing fewer points, or facing an offense that scores more, are the two directions
    c = ctx({"position": "DEF", "def_points_allowed_pg_recent": 15.0},
            {"def_points_allowed_pg_recent": 22.0})  # fmt: skip
    assert ex.agrees("def_points_allowed_pg_recent", c, effect=1.0)
    assert not ex.agrees("def_points_allowed_pg_recent", c, effect=-1.0)
    o = ctx({"position": "DEF", "opp_off_points_pg_recent": 30.0},
            {"opp_off_points_pg_recent": 20.0})  # fmt: skip
    assert ex.agrees("opp_off_points_pg_recent", o, effect=-1.0)


def test_a_defense_below_zero_still_gets_arrows() -> None:
    assert ex.strength(-1.0, -2.0) == -2


def test_kicker_and_defense_explanations_add_up_to_the_projection() -> None:
    from app.model.ml.team import project_team, team_training_table, train_team
    from app.services.shadow import recent_games
    from tests.unit.test_ml_team import RULES, week
    from tests.unit.test_ml_team_features import data

    d = data()
    models = ModelSet()
    for p in ("K", "DEF"):
        t = train_team(team_training_table(d, [2024, 2025], p), [2024, 2025], p, TINY_GRID)
        models.models.update(t.models)
        models.minor.update(t.minor)
        models.spreads.update(t.spreads)
    from app.model.ml.team_features import build_team_features

    rows = pd.concat([week(2025, 9, "K"), week(2025, 9, "DEF")], ignore_index=True)
    targets = rows[["gsis_id", "season", "week", "position", "team", "opponent"]]
    past, owner = recent_games(d, targets, 2025, 9)
    history = build_team_features(d, past)
    out = explain(models, rows, history, owner, RULES, team=True)
    points = project_team(models, rows, RULES)["points"].to_numpy()
    for i, reasons in enumerate(out):
        assert reasons[0]["name"] == "usual"
        assert (
            reasons[0]["note"]
            == ("Its" if rows.loc[i, "position"] == "DEF" else "His") + " last 5 games"
        )
        total = reasons[0]["value"] + sum(r["effect"] for r in reasons[1:])
        shown = {r["name"] for r in reasons[1:]}
        assert shown <= set(CATEGORIES)
        assert points[i] == pytest.approx(total, abs=0.3 * (len(CATEGORIES) - len(shown)) + 0.05)
