"""Why the model projects what it does this week (P4 step 9, ADR-080, ADR-084; kickers and
defenses since 2.1.0, ADR-088, with their own pipeline and wording: `team=True`).

Each projection is compared with **his usual**: the same model run on his last games. XGBoost
splits every prediction into one contribution per input (`pred_contribs`, in the model's own
units: log-scale for the volume models, plain for the rate models). The inputs are grouped into
eight categories; for each category we ask "what if this one were at his usual and the rest at
this week's?", and a fair split (Shapley values over the categories, 2^8 = 256 runs of the
projection pipeline, all in one batch) gives every category its share of the difference.

The screen shows the total difference in points and, per category, only a direction and a
strength with one real fact from the data ("26% of targets lately (usually 22%)"): a split of
overlapping effects is a convention, not a measurement, so per-category points are stored for
checking but never shown (ADR-084).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
import xgboost as xgb

from app.model.ml.project import availability, expected_stats, stat_variance
from app.model.scoring import score

if TYPE_CHECKING:
    from app.model.ml.train import ModelSet

USUAL_GAMES = 5  # his usual: the model on his last 5 games (owner, 2026-12-01)
CATEGORIES = (
    "role", "efficiency", "team", "matchup", "vegas", "teammates", "injury", "history",
)  # fmt: skip
HIDE_BELOW = 0.3  # points
SHOW_SHARE = 0.05  # of his usual: ↑ / ↓
STRONG_SHARE = 0.15  # ↑↑ / ↓↓
INJURY = "injury"  # also carries the availability multiplier (outside XGBoost)

VEGAS = frozenset({"implied_team", "implied_opponent", "spread", "total"})
MATCHUP = frozenset({"home", "dome", "rest_days"})
INJURY_INPUTS = frozenset({"report_status", "practice_status", "on_reserve", "back_from_reserve",
                           "depth_tier", "weeks_since_last_game"})  # fmt: skip
BACKGROUND = frozenset({"age", "draft_pick", "draft_round", "undrafted", "years_in_league",
                        "week_of_season", "early_season"})  # fmt: skip
WINDOWS = ("recent", "season", "last")
EFFICIENCY_STATS = frozenset({
    "catch_rate", "completion_rate", "int_rate", "pass_td_rate", "rec_td_rate", "rush_td_rate",
    "sack_rate", "yards_per_attempt", "yards_per_carry", "yards_per_catch", "yards_per_target",
})  # fmt: skip


def category_of(column: str) -> str:
    """The category of one model input. Raises KeyError for an input nobody has placed, so a new
    feature cannot silently land in the wrong reason (a test runs every live input through)."""
    if column.startswith("opp_") or column in MATCHUP:
        return "matchup"
    if column.startswith("team_"):
        return "team"
    if column in VEGAS:
        return "vegas"
    if column == "out_teammate_share":
        return "teammates"
    if column in INJURY_INPUTS:
        return "injury"
    if column in BACKGROUND or column.startswith("last_") or column.endswith("_games"):
        return "history"
    if column.startswith("def_"):  # a defense's own recent play (ADR-088)
        return "role"
    if column.startswith("k_"):  # a kicker's tries a game are his role, the rest his accuracy
        tries = column.startswith(("k_fga_", "k_pat_pg_")) and "_pg_" in column
        return "role" if tries else "efficiency"
    if column.endswith("_share_trend"):
        return "role"
    window, _, stat = column.partition("_")
    if window in ("recent", "season"):
        return "efficiency" if stat in EFFICIENCY_STATS else "role"
    raise KeyError(f"no explanation category for model input {column!r}")


# --------------------------------------------------------------------------- contributions
@dataclass
class Contribs:
    """Per target model: rows of one position, per-input contributions and the base value."""

    rows: np.ndarray  # positions (in the frame) of the rows this model predicts
    columns: list[str]
    values: np.ndarray  # (rows, inputs)
    bias: np.ndarray  # (rows,)
    count: bool  # Poisson model: prediction = exp(margin)


def contributions(models: ModelSet, features: pd.DataFrame) -> dict[tuple[str, str], Contribs]:
    out = {}
    positions = features["position"].to_numpy()
    for (position, name), model in models.models.items():
        at = np.flatnonzero(positions == position)
        if at.size == 0:
            continue
        matrix = xgb.DMatrix(features.iloc[at][model.features].astype(float), missing=np.nan)
        raw = np.asarray(model.booster.predict(matrix, pred_contribs=True), dtype=float)
        out[(position, name)] = Contribs(at, list(model.features), raw[:, :-1], raw[:, -1],
                                         model.target.kind == "count")  # fmt: skip
    return out


def by_category(c: Contribs) -> np.ndarray:
    """(rows, categories): the contributions summed per category."""
    idx = np.array([CATEGORIES.index(category_of(col)) for col in c.columns])
    out = np.zeros((c.values.shape[0], len(CATEGORIES)))
    np.add.at(out.T, idx, c.values.T)
    return out


def usual_of(history_values: np.ndarray, owner: np.ndarray, n_rows: int) -> np.ndarray:
    """Average of history rows per projected row (`owner[i]` = the row history row i belongs
    to); rows without history get zeros: the trees' base value alone, the position average."""
    width = history_values.shape[1]
    total = np.zeros((n_rows, width))
    count = np.zeros(n_rows)
    np.add.at(total, owner, history_values)
    np.add.at(count, owner, 1.0)
    return np.divide(total, count[:, None], out=np.zeros_like(total), where=count[:, None] > 0)


# --------------------------------------------------------------------------- the fair split
def masks() -> np.ndarray:
    """Every subset of the categories, as (2^n, n) booleans: True = this week's value."""
    n = len(CATEGORIES)
    return ((np.arange(2**n)[:, None] >> np.arange(n)) & 1).astype(bool)


def shapley(values: np.ndarray) -> np.ndarray:
    """values: (rows, 2^n), the projection for each subset (bit i set: category i at this
    week's). Returns (rows, n): each category's average change when switched on, over every
    order of switching them on. Sums exactly to values[:, full] - values[:, 0]."""
    n = len(CATEGORIES)
    out = np.zeros((values.shape[0], n))
    sizes = np.array([bin(m).count("1") for m in range(2**n)])
    weight = np.array([math.factorial(s) * math.factorial(n - s - 1) / math.factorial(n)
                       for s in range(n)])  # fmt: skip
    for i in range(n):
        bit = 1 << i
        without = np.array([m for m in range(2**n) if not m & bit])
        out[:, i] = (weight[sizes[without]] * (values[:, without | bit] - values[:, without])).sum(
            1
        )
    return out


def subset_points(
    models: ModelSet,
    features: pd.DataFrame,
    now: dict[tuple[str, str], np.ndarray],
    usual: dict[tuple[str, str], np.ndarray],
    contribs: dict[tuple[str, str], Contribs],
    mult_now: np.ndarray,
    mult_usual: np.ndarray,
    rules: Mapping[str, float],
    team: bool = False,
) -> np.ndarray:
    """(rows, 2^n): points as if he plays for every subset, through the same pipeline as
    `project` (expected stats, spreads, the league's scoring, availability), in one batch;
    `team`: kickers and defenses, through `project_team`'s pipeline."""
    m = masks()
    k, n_rows = len(m), len(features)
    positions = np.tile(features["position"].to_numpy(), k)
    predictions = pd.DataFrame(index=pd.RangeIndex(n_rows * k))
    for key, c in contribs.items():
        name = key[1]
        if name not in predictions.columns:
            predictions[name] = np.nan
        # margin per (subset, row): base + each category at this week's or his usual
        cat_now, cat_usual = now[key], usual[key]  # (rows, n)
        margin = c.bias[None, :] + np.where(m[:, None, :], cat_now[None], cat_usual[None]).sum(2)
        pred = np.exp(margin) if c.count else margin
        target_rows = (np.arange(k)[:, None] * n_rows + c.rows[None, :]).ravel()
        predictions.loc[target_rows, name] = pred.ravel()
    pos = pd.Series(positions, index=predictions.index)
    if team:
        from app.model.ml.team import STATS_BY_POSITION, expected_team_stats

        expected = expected_team_stats(predictions, pos, models.minor)
        stats = (*STATS_BY_POSITION["K"], *STATS_BY_POSITION["DEF"])
        variance = stat_variance(expected, pos, models.spreads, stats)
        raw = score(expected.assign(position=pos), rules, variance.assign(position=pos))
        raw = raw.where(pos == "DEF", raw.clip(lower=0.0))  # a defense can go below zero
    else:
        expected = expected_stats(predictions, pos, models.minor)
        variance = stat_variance(expected, pos, models.spreads)
        raw = score(expected.assign(position=pos), rules, variance.assign(position=pos))
        raw = raw.clip(lower=0.0)
    pts = raw.to_numpy().reshape(k, n_rows)
    inj = m[:, CATEGORIES.index(INJURY)]
    mult = np.where(inj[:, None], mult_now[None, :], mult_usual[None, :])
    return (pts * mult).T


# --------------------------------------------------------------------------- strength
def strength(effect: float, usual: float) -> int:
    """How strongly one reason moved him from his usual: -2 (↓↓), -1 (↓), 0 (too small to
    show), 1 (↑), 2 (↑↑). `effect` is the category's points from the fair split (never shown),
    `usual` his usual projection."""
    # Relative to his usual (owner, 2026-12-01): a 1-point swing is big for a 6-point flex and
    # small for a 22-point star. Under 0.3 points is never shown (ADR-080); on the owner's
    # league in week 13 these cutoffs show about 1.6 reasons a player, 1 in 5 of them doubled.
    if abs(effect) < HIDE_BELOW or usual == 0:
        return 0
    share = abs(effect) / abs(usual)  # a defense's usual can be below zero
    size = 2 if share >= STRONG_SHARE else (1 if share >= SHOW_SHARE else 0)
    return size if effect > 0 else -size


# --------------------------------------------------------------------------- facts
def _pct(x: float) -> str:
    return f"{x:.0%}"


def _one(x: float) -> str:
    return f"{x:.1f}"


def _whole(x: float) -> str:
    return f"{x:.0f}"


WINDOW_WORD = {"recent": "lately", "season": "this season"}
STAT_WORDS: dict[str, tuple[str, Callable[[float], str]]] = {
    "target_share": ("{} of targets", _pct),
    "carry_share": ("{} of carries", _pct),
    "attempt_share": ("{} of the team's passes", _pct),
    "air_share": ("{} of the team's air yards", _pct),
    "snap_share": ("on the field for {} of snaps", _pct),
    "targets_pg": ("{} targets a game", _one),
    "carries_pg": ("{} carries a game", _one),
    "attempts_pg": ("{} passes a game", _whole),
    "catch_rate": ("catching {} of targets", _pct),
    "completion_rate": ("completing {} of passes", _pct),
    "yards_per_target": ("{} yards a target", _one),
    "yards_per_catch": ("{} yards a catch", _one),
    "yards_per_carry": ("{} yards a carry", _one),
    "yards_per_attempt": ("{} yards a pass", _one),
    "rec_td_rate": ("a touchdown on {} of targets", _pct),
    "rush_td_rate": ("a touchdown on {} of carries", _pct),
    "pass_td_rate": ("a touchdown on {} of passes", _pct),
    "int_rate": ("intercepted on {} of passes", _pct),
    "sack_rate": ("sacked on {} of dropbacks", _pct),
    "team_pass_rate": ("team passing on {} of plays", _pct),
    "team_plays_pg": ("{} team plays a game", _whole),
    "team_points_pg": ("team scoring {} points a game", _whole),
}
VEGAS_WORDS: dict[str, tuple[str, Callable[[float], str]]] = {
    "implied_team": ("team projected to score {}", _whole),
    "implied_opponent": ("opponent projected to score {}", _whole),
    "total": ("game projected for {} total points", _whole),
}
ALLOWED_WORDS = {
    "targets_pg": "targets", "receiving_yards_pg": "receiving yards",
    "receiving_tds_pg": "receiving touchdowns", "carries_pg": "carries",
    "rushing_yards_pg": "rushing yards", "rushing_tds_pg": "rushing touchdowns",
    "passing_yards_pg": "passing yards", "pass_td_rate": "passing touchdown rate",
    "int_rate": "interception rate", "sack_rate": "sack rate",
}  # fmt: skip
BY_POSITION_ALLOWED = frozenset({"targets_pg", "receiving_yards_pg", "receiving_tds_pg",
                                 "carries_pg", "rushing_yards_pg", "rushing_tds_pg"})  # fmt: skip
# Kickers and defenses (ADR-088): their own inputs, in words.
BAND_WORDS = {"0_39": "under 40 yards", "40_49": "from 40-49 yards", "50p": "from 50+ yards"}
DEF_WORDS: dict[str, tuple[str, Callable[[float], str]]] = {
    "sacks": ("{} sacks a game", _one),
    "takeaways": ("{} takeaways a game", _one),
    "interceptions": ("{} interceptions a game", _one),
    "def_tds": ("{} defensive touchdowns a game", _one),
    "points_allowed": ("allowing {} points a game", _whole),
    "yards_allowed": ("allowing {} yards a game", _whole),
}
OPP_OFFENSE_WORDS: dict[str, tuple[str, Callable[[float], str]]] = {
    "points": ("scores {} points a game", _whole),
    "yards": ("gains {} yards a game", _whole),
    "sacked": ("gives up {} sacks a game", _one),
    "giveaways": ("turns it over {} times a game", _one),
}
# +1: more is better for this defense's points; -1: worse
OPP_OFFENSE_SIGN = {"points": -1.0, "yards": -1.0, "sacked": 1.0, "giveaways": 1.0}
STATUS_NAME = {1.0: "Questionable", 2.0: "Doubtful", 3.0: "Out"}
PRACTICE_NAME = {1.0: "full", 2.0: "limited", 3.0: "did not practice"}
GENERIC = {
    "role": "His role compared with his last games",
    "efficiency": "What he does with each chance, compared with his last games",
    "team": "His offense compared with his last games",
    "matchup": "This week's opponent and setting",
    "vegas": "How many points this game is projected for",
    "teammates": "Teammates in and out of the lineup",
    "injury": "His status this week",
    "history": "Last season and his career so far",
}


GENERIC_BY_POSITION = {
    "K": {**GENERIC, "role": "His kicking chances compared with his last games",
          "efficiency": "His accuracy compared with his last games",
          "matchup": "This week's setting", "history": "His games so far"},
    "DEF": {**GENERIC, "role": "The defense's play compared with its last games",
            "team": "Its own offense compared with its last games",
            "matchup": "The offense it faces this week", "history": "Its games so far"},
}  # fmt: skip


def ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


@dataclass
class FactContext:
    """What a fact may read for one row: this week's inputs, his usual inputs, and this week's
    ranks of every defense (per position) for the matchup facts."""

    row: Mapping[str, Any]
    usual: Mapping[str, float]
    ranks: Callable[[str, str], tuple[int, int] | None]  # (column, opponent) -> (rank, of)


def _text(x: Any) -> str:
    """A status as text: "" for None and for a missing value (NaN)."""
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else str(x).strip()


# Inputs where a higher value is worse for his points; the rest are better when higher, except
# those in NO_DIRECTION, whose effect depends on everything else (any arrow fits their fact).
WORSE_WHEN_HIGHER = ("int_rate", "sack_rate", "depth_tier")
NO_DIRECTION = frozenset({"home", "dome", "rest_days", "spread", "implied_opponent",
                          "report_status", "practice_status", "on_reserve", "back_from_reserve",
                          "weeks_since_last_game"})  # fmt: skip


def agrees(column: str, ctx: FactContext, effect: float) -> bool:
    """Does this input's own change point the same way as the reason's arrow? A true fact that
    moved the other way ("scoring 43 a game, usually 31" beside a down arrow) reads as a
    contradiction, so it is not shown."""
    if column in NO_DIRECTION:
        return True
    sign = -1.0 if column.endswith(WORSE_WHEN_HIGHER) else 1.0
    if column.startswith("opp_off_"):
        sign = OPP_OFFENSE_SIGN.get(column.removeprefix("opp_off_").split("_pg_")[0], 1.0)
    elif column.startswith("def_") and "_allowed_" in column:
        sign = -1.0
    if column.startswith("opp_") and not column.startswith("opp_off_"):
        rank = ctx.ranks(column, str(ctx.row.get("opponent", "")))
        if rank is None:
            return False
        r, of = rank
        top = 1.0 if r <= (of + 1) // 2 else -1.0
        return top * sign * effect > 0
    now, usual = _num(ctx.row.get(column)), _num(ctx.usual.get(column))
    if now is None or usual is None:
        return True
    return (now - usual) * sign * effect > 0


def _num(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def fact(column: str, ctx: FactContext) -> str | None:
    """One true sentence about `column` this week against his usual, or None when there is no
    wording for it (or no value)."""
    now, usual = _num(ctx.row.get(column)), _num(ctx.usual.get(column))
    position = str(ctx.row.get("position", ""))
    if position in ("K", "DEF"):
        team_text = _team_fact(column, now, usual, ctx)
        if team_text is not None or column.startswith(("k_", "def_", "opp_off_", "team_f",
                                                      "team_pat")):  # fmt: skip
            return team_text
    if column.startswith("opp_"):
        stat = column.removeprefix("opp_").rsplit("_", 1)[0]
        window = column.rsplit("_", 1)[1]
        rank = ctx.ranks(column, str(ctx.row.get("opponent", "")))
        if stat not in ALLOWED_WORDS or rank is None:
            return None
        r, of = rank
        top = r <= (of + 1) // 2
        place = r if top else of + 1 - r
        if stat.endswith("_pg"):
            word = "most" if top else "fewest"
        else:
            word = "highest" if top else "lowest"
        ranked = word if place == 1 else f"{ordinal(place)}-{word}"
        to = f" to {position}s" if stat in BY_POSITION_ALLOWED else ""
        when = f" {WINDOW_WORD[window]}" if window in WINDOW_WORD else ""
        return (f"{ctx.row.get('opponent')} allows the {ranked} {ALLOWED_WORDS[stat]}{to}{when} "
                f"(of {of} defenses this week)")  # fmt: skip
    if now is None:
        return "no scoring outlook for this game yet" if column in VEGAS else None
    if column in ("home", "dome"):
        yes, no = ("home game", "road game") if column == "home" else ("indoors", "outdoors")
        was = (
            ""
            if usual is None or round(usual) == now
            else f" (usually {yes if usual >= 0.5 else no})"
        )
        return (yes if now else no) + was
    if column == "rest_days":
        return f"{now:.0f} days of rest" + (f" (usually {usual:.0f})" if usual is not None else "")
    estimated = " (our estimate: no line posted yet)" if _num(ctx.row.get("line_estimated")) else ""
    if column == "spread":
        side = (
            f"favored by {now:.1f}"
            if now > 0
            else (f"underdog by {-now:.1f}" if now < 0 else "even game")
        )
        return (f"team {side}" if side != "even game" else side) + estimated
    if column in VEGAS_WORDS:
        text, fmt = VEGAS_WORDS[column]
        if estimated:  # "usually" would compare an estimate with real lines
            return text.format(fmt(now)) + estimated
        if usual is not None and fmt(usual) == fmt(now):
            return None
        return text.format(fmt(now)) + (f" (usually {fmt(usual)})" if usual is not None else "")
    if column == "out_teammate_share":
        if now > 0:
            return f"teammates with {_pct(now)} of the team's chances are out"
        return f"no teammates out (usually {_pct(usual)} of the chances missing)" if usual else None
    if column == "report_status":
        live = _text(ctx.row.get("injury_status"))
        return (
            f"listed {live or STATUS_NAME.get(now, '')}".strip()
            if (live or now in STATUS_NAME)
            else None
        )
    if column == "practice_status":
        return f"last practice: {PRACTICE_NAME[now]}" if now in PRACTICE_NAME else None
    if column == "depth_tier":
        if usual is not None and round(usual) == round(now):
            return None
        return f"No. {now:.0f} on the depth chart" + (
            f" (usually No. {usual:.0f})" if usual is not None else ""
        )
    if column == "on_reserve":
        return "on a reserve list" if now else None
    if column == "back_from_reserve":
        return "back from a reserve list" if now else None
    if column == "weeks_since_last_game":
        return f"first game in {now:.0f} weeks" if now > 1 else None
    window, _, stat = column.partition("_")
    key = column.rsplit("_", 1)[0] if column.startswith("team_") else stat
    if column.startswith("team_"):
        window = column.rsplit("_", 1)[1]
    if key in STAT_WORDS and window in WINDOW_WORD:
        text, fmt = STAT_WORDS[key]
        if usual is not None and fmt(usual) == fmt(now):
            return None  # "26% (usually 26%)" says nothing
        tail = f" (usually {fmt(usual)})" if usual is not None else ""
        return f"{text.format(fmt(now))} {WINDOW_WORD[window]}{tail}"
    return None


def _versus(text: str, fmt: Callable[[float], str], now: float, usual: float | None,
            window: str, usual_word: str = "usually") -> str | None:  # fmt: skip
    if usual is not None and fmt(usual) == fmt(now):
        return None
    tail = f" ({usual_word} {fmt(usual)})" if usual is not None else ""
    return f"{text.format(fmt(now))} {WINDOW_WORD[window]}{tail}"


def _team_fact(column: str, now: float | None, usual: float | None, ctx: FactContext) -> str | None:
    """A kicker's or defense's own input in words (ADR-088), or None."""
    if now is None or "_" not in column:
        return None
    window = column.rsplit("_", 1)[1]
    if window not in WINDOW_WORD:
        return None
    body = column.rsplit("_", 1)[0]
    if column.startswith("opp_off_"):
        stat = body.removeprefix("opp_off_").removesuffix("_pg")
        if stat not in OPP_OFFENSE_WORDS:
            return None
        text, fmt = OPP_OFFENSE_WORDS[stat]
        who = str(ctx.row.get("opponent", "")) or "The opponent"
        return _versus(f"{who} {text}", fmt, now, usual, window, "its recent opponents:")
    if column.startswith("def_"):
        stat = body.removeprefix("def_").removesuffix("_pg")
        if stat not in DEF_WORDS:
            return None
        text, fmt = DEF_WORDS[stat]
        return _versus(text, fmt, now, usual, window)
    for prefix, who in (("k_", ""), ("team_", "the offense sets up ")):
        if not column.startswith(prefix):
            continue
        rest = body.removeprefix(prefix)
        if rest == "pat_pg":
            return _versus(who + "{} extra-point tries a game", _one, now, usual, window)
        if rest == "pat_make":
            return _versus("making {} of extra points", _pct, now, usual, window)
        for band, words in BAND_WORDS.items():
            if rest == f"fga_{band}_pg":
                return _versus(who + "{} field-goal tries a game " + words, _one, now, usual,
                               window)  # fmt: skip
            if rest == f"make_{band}":
                return _versus("making {} " + words, _pct, now, usual, window)
    return None


# --------------------------------------------------------------------------- the whole thing
def _rank_lookup(features: pd.DataFrame) -> Callable[[str, str, str], tuple[int, int] | None]:
    """Rank of each opponent's allowed stat among this week's defenses, per position."""
    cache: dict[tuple[str, str], dict[str, int]] = {}
    positions = features["position"].astype(str)

    def look(column: str, opponent: str, position: str) -> tuple[int, int] | None:
        key = (column, position)
        if key not in cache:
            at = features[positions == position]
            per = at.groupby("opponent")[column].first().dropna()
            cache[key] = {
                str(k): int(v) for k, v in per.rank(ascending=False, method="min").items()
            }
        ranks = cache[key]
        return (ranks[opponent], len(ranks)) if opponent in ranks and len(ranks) > 1 else None

    return look


def _at(
    look: Callable[[str, str, str], tuple[int, int] | None],
    position: str,
    column: str,
    opponent: str,
) -> tuple[int, int] | None:
    return look(column, opponent, position)


def explain(
    models: ModelSet,
    features: pd.DataFrame,
    history: pd.DataFrame,
    owner: np.ndarray,
    rules: Mapping[str, float],
    team: bool = False,
) -> list[list[dict[str, Any]]]:
    """Factors for every row of `features` (this week, as `project` takes them). `history`:
    build_features rows for his last USUAL_GAMES games, `owner[i]` = the `features` row history
    row i belongs to. Per row: first `usual` (or `average`: no recent games) with his usual
    points, then each category worth showing, strongest first, with its strength (-2..2) as
    `value`, its fair-split points as `effect` (stored, not shown) and a fact as `note`."""
    n_rows = len(features)
    if n_rows == 0:
        return []
    features = features.reset_index(drop=True)
    history = history.reset_index(drop=True)
    now_c = contributions(models, features)
    hist_c = contributions(models, history) if len(history) else {}
    now: dict[tuple[str, str], np.ndarray] = {}
    usual: dict[tuple[str, str], np.ndarray] = {}
    column_moves: dict[int, dict[str, float]] = {i: {} for i in range(n_rows)}
    for key, c in now_c.items():
        now[key] = by_category(c)
        h = hist_c.get(key)
        full = np.zeros((n_rows, len(c.columns)))
        if h is not None:
            full = usual_of(h.values, owner[h.rows], n_rows)
        usual_cols = full[c.rows]
        usual[key] = by_category(Contribs(c.rows, c.columns, usual_cols, c.bias, c.count))
        for j, row in enumerate(c.rows):  # how far each input moved him, for picking the fact
            moves = column_moves[int(row)]
            for col, d in zip(c.columns, c.values[j] - usual_cols[j], strict=True):
                moves[col] = moves.get(col, 0.0) + float(d)

    def mult_of(frame: pd.DataFrame) -> np.ndarray:
        if team:  # kickers ruled out score 0; nothing else changes (ADR-088)
            from app.model.ml.team import team_play

            return team_play(frame).to_numpy(float)
        return availability(frame, models.trim, models.play_rates)["mult"].to_numpy(float)

    mult_now = mult_of(features)
    mult_usual = np.ones(n_rows)
    if len(history):
        hist_mult = mult_of(history)
        has = np.bincount(owner, minlength=n_rows) > 0
        mult_usual = np.where(has, usual_of(hist_mult[:, None], owner, n_rows)[:, 0], 1.0)
    values = subset_points(models, features, now, usual, now_c, mult_now, mult_usual, rules, team)
    effects = shapley(values)
    numeric = history.select_dtypes("number")
    means = numeric.groupby(owner).mean() if len(history) else numeric
    usual_inputs: dict[Any, dict[str, float]] = means.to_dict("index")  # type: ignore[assignment]
    has_history = set(np.unique(owner).tolist()) if len(history) else set()
    look = _rank_lookup(features)
    records: list[dict[str, Any]] = features.to_dict("records")  # type: ignore[assignment]
    out: list[list[dict[str, Any]]] = []
    for i in range(n_rows):
        base = float(values[i, 0])
        position = str(records[i]["position"])
        whose = "Its" if position == "DEF" else "His"
        first = ({"name": "usual", "value": round(base, 2), "effect": 0.0,
                  "note": f"{whose} last {USUAL_GAMES} games"} if i in has_history else
                 {"name": "average", "value": round(base, 2), "effect": 0.0,
                  "note": f"An average {position}: no recent games"})  # fmt: skip
        ctx = FactContext(records[i], usual_inputs.get(i, {}), partial(_at, look, position))
        if mult_now[i] == 0.0:  # ruled out: nothing else matters this week
            status = _text(records[i].get("injury_status")) or "on a reserve list"
            note = status if status.startswith("on ") else f"listed {status}"
            gone = {"name": INJURY, "value": -2, "effect": round(float(values[i, -1]) - base, 2),
                    "note": note[0].upper() + note[1:]}  # fmt: skip
            out.append([first, gone])
            continue
        reasons: list[dict[str, Any]] = []
        for k, cat in enumerate(CATEGORIES):
            effect = float(effects[i, k])
            s = strength(effect, base)
            if s == 0:
                continue
            reasons.append({"name": cat, "value": s, "effect": round(effect, 2),
                            "note": _pick_fact(cat, effect, column_moves[i], ctx)})  # fmt: skip
        reasons.sort(key=lambda r: -abs(float(r["effect"])))
        out.append([first, *reasons])
    return out


def _pick_fact(category: str, effect: float, moves: Mapping[str, float], ctx: FactContext) -> str:
    """The input of this category that moved him most in the reason's direction, in words;
    the category's general wording when none has a sentence."""
    if category == INJURY and effect < 0:  # the trim and the chance follow the listing
        live = _text(ctx.row.get("injury_status"))
        if live:
            return f"Listed {live}"
    mine = [(col, d) for col, d in moves.items() if category_of(col) == category]
    same = sorted((x for x in mine if x[1] * effect > 0), key=lambda x: -abs(x[1]))
    for col, _ in same:
        text = fact(col, ctx) if agrees(col, ctx, effect) else None
        if text:
            return text[0].upper() + text[1:]
    position = str(ctx.row.get("position", ""))
    return GENERIC_BY_POSITION.get(position, GENERIC)[category]
