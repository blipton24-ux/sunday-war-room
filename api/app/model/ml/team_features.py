"""Model inputs for kickers and team defenses (P4 step 12b).

One row per kicker-game or defense-game, built like the skill-player table (`features.py`):
every value comes from games strictly before the row's week (`_asof`), in a "recent" window
(the last RECENT_GAMES games, reaching back into last season) and a season-to-date window
(empty in week 1). Game context (betting line or its estimate, home, dome, rest) is shared with
the skill players. Weather is left out for now (owner, 2026-12-16: dome or not carries the
biggest part; wind is a later experiment, backlog M-41).

Kickers: his team's scoring and plays, the team's field-goal tries per game by distance band
(whoever kicked them), and his own tries and make rates by band. Defenses: their own sacks,
takeaways, touchdowns, points and yards allowed; the opponent's offense as other defenses saw
it (points, yards, sacks taken, giveaways a game).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.model.ml.data import ModelData
from app.model.ml.features import (
    TARGET_COLUMNS,
    _asof,
    _game_features,
    _ratio,
    _season_only,
    _t,
    _team_features,
    _windows,
    player_games,
)

KICKERS = ("K",)
DEFENSES = ("DEF",)
TEAM_POSITIONS = ("K", "DEF")
WINDOWS = ("recent", "season")

# field-goal distance bands: nflverse's columns summed into the three most leagues score
BANDS: dict[str, tuple[str, ...]] = {
    "0_39": ("0_19", "20_29", "30_39"),
    "40_49": ("40_49",),
    "50p": ("50_59", "60_"),
}
DEFENSE_STATS: dict[str, tuple[str, ...]] = {
    "sacks": ("def_sacks",),
    "takeaways": ("def_interceptions", "fumble_recovery_opp"),
    "interceptions": ("def_interceptions",),
    "def_tds": ("def_tds", "special_teams_tds"),
    "points_allowed": ("points_allowed",),
    "yards_allowed": ("yards_allowed",),
}


def _sum(df: pd.DataFrame, columns: tuple[str, ...]) -> pd.Series:
    out = pd.Series(0.0, index=df.index)
    for c in columns:
        if c in df.columns:
            out = out + df[c].astype(float).fillna(0.0)
    return out


def kicker_games(stats: pd.DataFrame) -> pd.DataFrame:
    """Kicker-games with tries and makes per distance band and extra points."""
    k = stats[stats["position"].isin(KICKERS)].copy()
    for band, parts in BANDS.items():
        made = _sum(k, tuple(f"fg_made_{p}" for p in parts))
        missed = _sum(k, tuple(f"fg_missed_{p}" for p in parts))
        k[f"fga_{band}"] = made + missed
        k[f"fgm_{band}"] = made
    k["pat_att"] = _sum(k, ("pat_att",))
    k["pat_made"] = _sum(k, ("pat_made",))
    k["games"] = 1.0
    k["t"] = _t(k)
    return k


KICK_SUMS = (*(f"fga_{b}" for b in BANDS), *(f"fgm_{b}" for b in BANDS), "pat_att", "pat_made",
             "games")  # fmt: skip


def _kicker_features(kicks: pd.DataFrame, tg: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"_row": tg["_row"].to_numpy()})
    # his own tries and makes
    mine = _windows(kicks, ["gsis_id"], KICK_SUMS)
    m = _asof(tg[["_row", "gsis_id", "t", "season"]], mine, ["gsis_id"])
    _season_only(m, m["season"], [f"season_{c}" for c in KICK_SUMS])
    m = m.set_index("_row").reindex(out["_row"])
    for w in WINDOWS:
        for b in BANDS:
            out[f"k_fga_{b}_pg_{w}"] = _ratio(m[f"{w}_fga_{b}"], m[f"{w}_games"]).to_numpy()
            out[f"k_make_{b}_{w}"] = _ratio(m[f"{w}_fgm_{b}"], m[f"{w}_fga_{b}"]).to_numpy()
            out[f"k_fga_{b}_{w}"] = m[f"{w}_fga_{b}"].to_numpy()
        out[f"k_pat_pg_{w}"] = _ratio(m[f"{w}_pat_att"], m[f"{w}_games"]).to_numpy()
        out[f"k_pat_make_{w}"] = _ratio(m[f"{w}_pat_made"], m[f"{w}_pat_att"]).to_numpy()
    out["k_games"] = m["season_games"].fillna(0.0).to_numpy()
    # the team's kicking, whoever kicked (a new kicker inherits his offense's chances)
    team = kicks.groupby(["team", "season", "week"])[list(KICK_SUMS)].sum().reset_index()
    team["games"] = 1.0
    team["t"] = _t(team)
    tw = _windows(team, ["team"], KICK_SUMS)
    t = _asof(tg[["_row", "team", "t", "season"]], tw, ["team"])
    _season_only(t, t["season"], [f"season_{c}" for c in KICK_SUMS])
    t = t.set_index("_row").reindex(out["_row"])
    for w in WINDOWS:
        for b in BANDS:
            out[f"team_fga_{b}_pg_{w}"] = _ratio(t[f"{w}_fga_{b}"], t[f"{w}_games"]).to_numpy()
        out[f"team_pat_pg_{w}"] = _ratio(t[f"{w}_pat_att"], t[f"{w}_games"]).to_numpy()
    return out.set_index("_row")


DEF_SUMS = (*DEFENSE_STATS, "games")
# the offense a defense faced, as that defense's row recorded it
OFFENSE_SUMS = ("points_allowed", "yards_allowed", "sacks", "takeaways", "games")


def defense_games(stats: pd.DataFrame) -> pd.DataFrame:
    d = stats[stats["position"].isin(DEFENSES)].copy()
    for name, cols in DEFENSE_STATS.items():
        d[name] = _sum(d, cols)
    d["games"] = 1.0
    d["t"] = _t(d)
    return d


def _defense_features(defs: pd.DataFrame, tg: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"_row": tg["_row"].to_numpy()})
    own = _windows(defs, ["team"], DEF_SUMS)
    m = _asof(tg[["_row", "team", "t", "season"]], own, ["team"])
    _season_only(m, m["season"], [f"season_{c}" for c in DEF_SUMS])
    m = m.set_index("_row").reindex(out["_row"])
    for w in WINDOWS:
        for c in DEFENSE_STATS:
            out[f"def_{c}_pg_{w}"] = _ratio(m[f"{w}_{c}"], m[f"{w}_games"]).to_numpy()
    # the opponent's offense: every defense row against it, keyed by that offense
    faced = defs.rename(columns={"team": "_defense", "opponent": "offense"})
    faced = faced.groupby(["offense", "season", "week"])[list(OFFENSE_SUMS)].sum().reset_index()
    faced["t"] = _t(faced)
    ow = _windows(faced, ["offense"], OFFENSE_SUMS)
    left = tg[["_row", "opponent", "t", "season"]].rename(columns={"opponent": "offense"})
    o = _asof(left, ow, ["offense"])
    _season_only(o, o["season"], [f"season_{c}" for c in OFFENSE_SUMS])
    o = o.set_index("_row").reindex(out["_row"])
    for w in WINDOWS:
        out[f"opp_off_points_pg_{w}"] = _ratio(o[f"{w}_points_allowed"], o[f"{w}_games"]).to_numpy()
        out[f"opp_off_yards_pg_{w}"] = _ratio(o[f"{w}_yards_allowed"], o[f"{w}_games"]).to_numpy()
        out[f"opp_off_sacked_pg_{w}"] = _ratio(o[f"{w}_sacks"], o[f"{w}_games"]).to_numpy()
        out[f"opp_off_giveaways_pg_{w}"] = _ratio(o[f"{w}_takeaways"], o[f"{w}_games"]).to_numpy()
    return out.set_index("_row")


def build_team_features(
    data: ModelData, targets: pd.DataFrame, fill_lines: bool = True
) -> pd.DataFrame:
    """`targets`: TARGET_COLUMNS, one row per kicker- or defense-week to project. Returns
    `targets` (same order) plus every model input; kicker inputs are empty on defense rows and
    defense inputs on kicker rows (each position trains its own models)."""
    missing = set(TARGET_COLUMNS) - set(targets.columns)
    if missing:
        raise ValueError(f"targets is missing {sorted(missing)}")
    other = set(targets["position"]) - set(TEAM_POSITIONS)
    if other:
        raise ValueError(f"build_team_features takes K and DEF rows only, got {sorted(other)}")
    tg = targets.reset_index(drop=True).copy()
    tg["season"] = tg["season"].astype(int)
    tg["week"] = tg["week"].astype(int)
    tg["_row"] = np.arange(len(tg))
    tg["t"] = _t(tg)

    stats = data.stats
    context = _game_features(data.games, tg, fill_lines).drop(columns=["kickoff_at"])
    offense = _team_features(player_games(stats), data.games, tg)
    parts = [context, offense]
    k = tg[tg["position"].isin(KICKERS)]
    if not k.empty:
        parts.append(_kicker_features(kicker_games(stats), k))
    d = tg[tg["position"].isin(DEFENSES)]
    if not d.empty:
        parts.append(_defense_features(defense_games(stats), d))
    features = pd.concat([p.reindex(tg["_row"]) for p in parts], axis=1)
    return pd.concat([targets.reset_index(drop=True), features.reset_index(drop=True)], axis=1)
