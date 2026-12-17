"""Kickers and team defenses in model 2.1.0 (P4 step 12, ADR-088): training and projection.

Same method as the skill positions (ADR-060): XGBoost predicts each stat (`targets.KICKER_TARGETS`,
`targets.DEFENSE_TARGETS`) from `team_features`, expected stats are scored with each league's
rules, and range rules (points- and yards-allowed tiers) are scored over a learned spread
(ADR-064). Each position trains on its own table, so a kicker model never sees defense inputs.

Kickers: tries per distance band times the make rate; nflverse's finer bands (0-19, 20-29,
30-39; 50-59, 60+) get the band's tries by their league-wide share. Defenses: the modelled
counts, plus league-average per-game rates for the rare ones (forced fumbles, two-point returns,
one-point safeties). A defense always plays; a kicker listed Out (or on a reserve list) scores 0.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd

from app.model.ml.data import ModelData
from app.model.ml.features import TARGET_COLUMNS
from app.model.ml.project import Key, _col, fit_spreads, stat_variance
from app.model.ml.targets import BY_POSITION
from app.model.ml.team_features import BANDS, build_team_features
from app.model.ml.train import GRID, ModelSet, TrainingTable, fit, train_all, training_table
from app.model.projection import INJURY_MULTIPLIER
from app.model.scoring import score

TEAM_POSITIONS = ("K", "DEF")
SUB_BANDS = {band: parts for band, parts in BANDS.items() if len(parts) > 1}
DEFENSE_MINOR = ("def_fumbles_forced", "two_pt_returns", "one_pt_safeties")
KICKER_STATS = (
    *(f"fg_{kind}_{p}" for kind in ("made", "missed") for parts in BANDS.values() for p in parts),
    "fg_att", "fg_made", "fg_missed", "pat_att", "pat_made", "pat_missed",
)  # fmt: skip
DEFENSE_STATS = (
    "def_sacks", "def_interceptions", "fumble_recovery_opp", "def_tds", "special_teams_tds",
    "def_safeties", "def_fg_blocks", "points_allowed", "yards_allowed", *DEFENSE_MINOR,
)  # fmt: skip
STATS_BY_POSITION = {"K": KICKER_STATS, "DEF": DEFENSE_STATS}


def label_columns(stats: pd.DataFrame) -> pd.DataFrame:
    """The raw rows plus the label columns the targets read (band totals, blocks)."""
    out = stats.copy()
    for band, parts in BANDS.items():
        made = sum((_col(out, f"fg_made_{p}") for p in parts), start=pd.Series(0.0, out.index))
        missed = sum((_col(out, f"fg_missed_{p}") for p in parts), start=pd.Series(0.0, out.index))
        out[f"fgm_{band}"] = made
        out[f"fga_{band}"] = made + missed
    out["blocks"] = (
        _col(out, "def_fg_blocks") + _col(out, "def_punt_blocks") + _col(out, "def_pat_blocks")
    )
    return out


def team_training_table(data: ModelData, seasons: Sequence[int], position: str) -> TrainingTable:
    """Every kicker- or defense-game of `position` in `seasons`, with its inputs and labels."""
    s = data.stats
    games = s[(s["position"] == position) & s["season"].isin(list(seasons))]
    games = games.reset_index(drop=True)
    features = build_team_features(data, games[list(TARGET_COLUMNS)])
    return TrainingTable(features, label_columns(games))


def fit_team_minor(table: TrainingTable, position: str) -> dict[Key, float]:
    """Kickers: each fine band's share of its band's tries. Defenses: per-game rates."""
    rows = table.stats[(table.features["position"] == position).to_numpy()]
    out: dict[Key, float] = {}
    if position == "K":
        for parts in SUB_BANDS.values():
            tries = {p: float((_col(rows, f"fg_made_{p}") + _col(rows, f"fg_missed_{p}")).sum())
                     for p in parts}  # fmt: skip
            total = sum(tries.values())
            for p in parts:
                out[(position, f"share_{p}")] = tries[p] / total if total else 1.0 / len(parts)
    else:
        for stat in DEFENSE_MINOR:
            out[(position, stat)] = float(_col(rows, stat).mean()) if len(rows) else 0.0
    return out


def expected_team_stats(
    predictions: pd.DataFrame, positions: pd.Series, minor: Mapping[Key, float]
) -> pd.DataFrame:
    """Expected stats per row, in the columns the scoring rules read."""

    def p(name: str, upper: float | None = None) -> pd.Series:
        return _col(predictions, name).clip(lower=0.0, upper=upper)

    out = pd.DataFrame(index=predictions.index)
    is_k = (positions == "K").to_numpy()
    is_d = (positions == "DEF").to_numpy()
    for stat in (*KICKER_STATS, *DEFENSE_STATS):
        out[stat] = 0.0
    made_total = pd.Series(0.0, index=out.index)
    tries_total = pd.Series(0.0, index=out.index)
    for band, parts in BANDS.items():
        tries = p(f"k_fga_{band}")
        made = tries * p(f"k_make_{band}", 1.0)
        for part in parts:
            share = minor.get(("K", f"share_{part}"), 1.0) if len(parts) > 1 else 1.0
            out[f"fg_made_{part}"] = np.where(is_k, made * share, 0.0)
            out[f"fg_missed_{part}"] = np.where(is_k, (tries - made) * share, 0.0)
        made_total += made
        tries_total += tries
    out["fg_att"] = np.where(is_k, tries_total, 0.0)
    out["fg_made"] = np.where(is_k, made_total, 0.0)
    out["fg_missed"] = np.where(is_k, tries_total - made_total, 0.0)
    pat = p("k_pat_att")
    pat_made = pat * p("k_pat_rate", 1.0)
    out["pat_att"] = np.where(is_k, pat, 0.0)
    out["pat_made"] = np.where(is_k, pat_made, 0.0)
    out["pat_missed"] = np.where(is_k, pat - pat_made, 0.0)
    for stat, target in (("def_sacks", "d_sacks"), ("def_interceptions", "d_interceptions"),
                         ("fumble_recovery_opp", "d_fumble_recoveries"), ("def_tds", "d_def_tds"),
                         ("special_teams_tds", "d_st_tds"), ("def_safeties", "d_safeties"),
                         ("def_fg_blocks", "d_blocks"), ("points_allowed", "d_points_allowed"),
                         ("yards_allowed", "d_yards_allowed")):  # fmt: skip
        out[stat] = np.where(is_d, p(target), 0.0)
    for stat in DEFENSE_MINOR:
        out[stat] = np.where(is_d, minor.get(("DEF", stat), 0.0), 0.0)
    return out


def train_team(
    table: TrainingTable,
    train_seasons: Sequence[int],
    position: str,
    grid: Sequence[dict[str, Any]] = GRID,
    upto: tuple[int, int] | None = None,
) -> ModelSet:
    """Every model for one of K or DEF, its spreads (out of sample, like the skill positions)
    and its minor rates."""
    if position not in TEAM_POSITIONS:
        raise ValueError(f"train_team trains K or DEF, not {position}")
    out = ModelSet()
    for target in BY_POSITION[position]:
        out.models[(position, target.name)] = fit(
            table, position, target, train_seasons, grid, upto
        )
    seasons = sorted(set(train_seasons))
    before = table.seasons(seasons[:-1])
    held = table.seasons(seasons[-1:])
    expected = expected_team_stats(
        out.predict(held.features, inner=True),
        held.features["position"],
        fit_team_minor(before, position),
    )
    out.spreads = fit_spreads(
        expected, held.stats, held.features["position"], STATS_BY_POSITION[position]
    )
    everything = table.seasons(seasons)
    if upto is not None:
        everything = table.seasons([*seasons, upto[0]]).before(*upto)
    out.minor = fit_team_minor(everything, position)
    return out


def team_play(features: pd.DataFrame) -> pd.Series:
    """The chance each row plays: 0 for a kicker listed Out or on a reserve list, else 1."""
    status = (
        features["injury_status"].fillna("").astype(str).str.strip().str.lower()
        if "injury_status" in features.columns
        else pd.Series("", index=features.index)
    )
    out_kicker = (features["position"].astype(str) == "K") & status.map(INJURY_MULTIPLIER).eq(0.0)
    return pd.Series(1.0, index=features.index).where(~out_kicker, 0.0)


def project_team(
    models: ModelSet, features: pd.DataFrame, rules: Mapping[str, float]
) -> pd.DataFrame:
    """Points for kicker and defense rows under one league's rules: `points`, `p_play` (1, or 0
    for a kicker who is out), `expected` and every expected stat (`exp_<stat>`). A defense can
    score below zero; a kicker cannot."""
    positions = features["position"].astype(str)
    expected = expected_team_stats(models.predict(features), positions, models.minor)
    stats = (*KICKER_STATS, *DEFENSE_STATS)
    variance = stat_variance(expected, positions, models.spreads, stats)
    raw = score(expected.assign(position=positions), rules, variance.assign(position=positions))
    raw = raw.where(positions == "DEF", raw.clip(lower=0.0))
    p_play = team_play(features)
    out = pd.DataFrame(index=features.index)
    out["points"] = (raw * p_play).round(2)
    out["p_play"] = p_play
    out["expected"] = out["points"]
    for stat in stats:
        out[f"exp_{stat}"] = expected[stat]
    return out


def merge(into: ModelSet, other: ModelSet) -> ModelSet:
    """One model set holding both (positions never overlap: skill, K, DEF)."""
    into.models.update(other.models)
    into.minor.update(other.minor)
    into.spreads.update(other.spreads)
    into.trim.update(other.trim)
    into.play_rates.update(other.play_rates)
    return into


def train_with_team(
    data: ModelData,
    first: int,
    season: int,
    upto: tuple[int, int] | None = None,
    grid: Sequence[dict[str, Any]] = GRID,
) -> ModelSet:
    """Every 2.1.0 model (P4 step 12e): the skill positions, then kickers and defenses, trained
    on seasons `first` to `season - 1` plus `upto`'s weeks, in one model set."""
    seasons = range(first, season + 1)
    models = train_all(training_table(data, seasons), list(range(first, season)), grid=grid,
                       upto=upto)  # fmt: skip
    for position in TEAM_POSITIONS:
        table = team_training_table(data, seasons, position)
        merge(models, train_team(table, list(range(first, season)), position, grid, upto))
    return models
