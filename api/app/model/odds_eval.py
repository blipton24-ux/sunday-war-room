"""The playoff-odds replay's own logic (P5 step 4): practice leagues, what really happened in
them, the two simple guesses the odds must beat, and the measures. Pure; the script
`app/scripts/evaluate_odds.py` feeds it and writes the report.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from app.adapters.base import SeasonRules
from app.model.distribution import Calibration, PositionFit
from app.model.season_sim import Game, SimPlayer, SimTeam, simulate_season
from app.model.value import best_lineup, starting_slots

MOVE_GAIN = 10.0  # rest-of-season points a free agent must add to be worth a move
BOOTSTRAP = 2000
ALL_WEEKS = range(1, 19)


def _one_qb(spread: float) -> Calibration:
    fit = PositionFit(a=max(spread, 1.0), b=0.0, z10=-1.2816 if spread else 0.0, z50=0.0,
                      z90=1.2816 if spread else 0.0, floor=-1e9, n=1)  # fmt: skip
    return Calibration("replay", "replay", {"QB": fit})


def player_pool(stats: pd.DataFrame, season: int, week: int) -> pd.DataFrame:
    """Who could be rostered in `week`: everyone with a game last season or this one, on the
    team he had then. A player whose first game of the season is still to come is on the team
    he played it for (rosters are public before he plays)."""
    now = stats[(stats["season"] == season)].sort_values("week")
    before = now[now["week"] < week].groupby("gsis_id").tail(1)
    later = now[now["week"] >= week].groupby("gsis_id").head(1)
    last = stats[stats["season"] == season - 1].sort_values("week").groupby("gsis_id").tail(1)
    both = pd.concat([before, later, last]).drop_duplicates("gsis_id", keep="first")
    return both[["gsis_id", "position", "team"]].reset_index(drop=True)


def snake_draft(
    players: pd.DataFrame,
    teams: int,
    limits: Mapping[str, int],
    rng: np.random.Generator,
    noise: float = 0.15,
) -> list[list[str]]:
    """A snake draft by `value` over the last starter's, each manager seeing it a little
    differently. `limits`: how many of each position a team takes (they add up to the roster)."""
    ranked = players.sort_values("value", ascending=False).reset_index(drop=True)
    starters = {p: max(1, round(n / 2)) for p, n in limits.items()}
    level = {}
    for position, group in ranked.groupby("position"):
        nth = min(len(group), teams * starters.get(str(position), 1)) - 1
        level[position] = float(group["value"].iloc[nth])
    worth = (ranked["value"] - ranked["position"].map(level).fillna(0.0)).to_numpy(float)
    spread = noise * np.abs(ranked["value"].to_numpy(float))
    ids = ranked["gsis_id"].tolist()
    positions = ranked["position"].tolist()

    taken = np.zeros(len(ranked), dtype=bool)
    have: list[dict[str, int]] = [{} for _ in range(teams)]
    rosters: list[list[str]] = [[] for _ in range(teams)]
    for round_index in range(sum(limits.values())):
        order = range(teams) if round_index % 2 == 0 else range(teams - 1, -1, -1)
        for t in order:
            seen = worth + spread * rng.standard_normal(len(ranked))
            open_now = np.array(
                [have[t].get(p, 0) < limits.get(p, 0) for p in positions], dtype=bool
            )
            seen[taken | ~open_now] = -np.inf
            pick = int(np.argmax(seen))
            if not np.isfinite(seen[pick]):
                continue
            taken[pick] = True
            have[t][positions[pick]] = have[t].get(positions[pick], 0) + 1
            rosters[t].append(ids[pick])
    return rosters


def round_robin(
    team_ids: Sequence[int], weeks: Sequence[int], rng: np.random.Generator
) -> list[Game]:
    """A round-robin schedule in a random order, repeated to fill the weeks."""
    ring = [int(t) for t in rng.permutation(np.array(team_ids))]
    n = len(ring)
    rounds = []
    for _ in range(n - 1):
        rounds.append([(ring[i], ring[n - 1 - i]) for i in range(n // 2)])
        ring = [ring[0], ring[-1], *ring[1:-1]]
    return [(week, h, a) for i, week in enumerate(weeks) for h, a in rounds[i % len(rounds)]]


def started_points(
    slots: Sequence[str],
    roster: Sequence[str],
    positions: Mapping[str, str],
    projected: Mapping[str, float],
    actual: Mapping[str, float],
) -> float:
    """What the best projected lineup of those who played really scored. `actual` holds only
    the players who took the field (inactives are named before kickoff)."""
    playing = [p for p in roster if p in actual]
    pairs = [(positions[p], projected.get(p, 0.0)) for p in playing]
    _, used = best_lineup(starting_slots(slots), pairs)
    return float(sum(actual[playing[i]] for i in used))


def weekly_moves(
    rosters: Sequence[Sequence[str]],
    positions: Mapping[str, str],
    value: Mapping[str, float],
    order: Sequence[int],
) -> list[list[str]]:
    """One add and drop per team at most, in `order`: the same-position swap that gains the
    most rest-of-season points, if it gains at least MOVE_GAIN."""
    out = [list(r) for r in rosters]
    owned = {p for r in out for p in r}
    best_free: dict[str, list[str]] = {}
    for p in sorted(value, key=lambda p: (-value[p], p)):
        if p not in owned and p in positions:
            best_free.setdefault(positions[p], []).append(p)
    for t in order:
        options = [
            (value.get(free[0], 0.0) - value.get(mine, 0.0), mine, free[0])
            for mine in out[t]
            if (free := best_free.get(positions[mine]))
        ]
        if not options:
            continue
        gain, drop, add = max(options)
        if gain >= MOVE_GAIN:
            out[t][out[t].index(drop)] = add
            best_free[positions[add]].remove(add)
    return out


def season_outcome(
    scores: Mapping[int, Mapping[int, float]],
    schedule: Sequence[Game],
    rules: SeasonRules,
    *,
    divisions: Mapping[int, int | None] | None = None,
    played: Sequence[tuple[int, int, float]] = (),
) -> tuple[set[int], int]:
    """(playoff teams, champion) from every team's real score each week: the same standings and
    bracket code as the simulation, with nothing left to chance. `scores`: team -> week."""
    teams = [
        SimTeam(t, [SimPlayer(t, "QB", weeks)], division=(divisions or {}).get(t))
        for t, weeks in scores.items()
    ]
    odds = simulate_season(
        teams, schedule, ["QB"], rules, rules.start_week, _one_qb(0.0), played=played, runs=1
    )
    made = {t for t, o in odds.items() if o.playoffs == 1.0}
    return made, max(odds, key=lambda t: odds[t].title)


def coin_flip_odds(
    record: Mapping[int, tuple[float, float, int | None]],
    schedule: Sequence[Game],
    rules: SeasonRules,
    week: int,
    *,
    runs: int = 2000,
    seed: int = 0,
) -> dict[int, tuple[float, float]]:
    """(playoff, title) chances if every game left were a coin flip. `record`: team -> (wins,
    points scored, division) so far."""
    level = dict.fromkeys(ALL_WEEKS, 100.0)
    teams = [
        SimTeam(t, [SimPlayer(t, "QB", level)], wins=int(wins), ties=round((wins % 1) * 2),
                points_for=points, division=division)
        for t, (wins, points, division) in record.items()
    ]  # fmt: skip
    odds = simulate_season(
        teams, schedule, ["QB"], rules, week, _one_qb(20.0), runs=runs, seed=seed
    )
    return {t: (o.playoffs, o.title) for t, o in odds.items()}


# --------------------------------------------------------------------------- measures
def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def reliability(p: np.ndarray, y: np.ndarray, league: np.ndarray) -> pd.DataFrame:
    """By ten-point band: rows, leagues they come from, the mean chance said and how often it
    happened."""
    band = np.minimum((p * 10).astype(int), 9)
    frame = pd.DataFrame({"band": band, "p": p, "y": y, "league": league})
    return frame.groupby("band", as_index=False).agg(
        rows=("p", "size"), leagues=("league", "nunique"), said=("p", "mean"),
        happened=("y", "mean"),
    )  # fmt: skip


def bootstrap_difference(
    a: np.ndarray, b: np.ndarray, y: np.ndarray, league: np.ndarray, seed: int = 2026
) -> tuple[float, float, float]:
    """Brier(a) - Brier(b) and its 95% interval, resampling whole leagues: teams in one league
    play each other, so their results are not separate pieces of evidence."""
    diff = (a - y) ** 2 - (b - y) ** 2
    frame = pd.DataFrame({"league": league, "diff": diff}).groupby("league")["diff"]
    sums, sizes = frame.sum().to_numpy(), frame.size().to_numpy()
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(sums), (BOOTSTRAP, len(sums)))
    draws = sums[picks].sum(axis=1) / sizes[picks].sum(axis=1)
    low, high = np.quantile(draws, [0.025, 0.975])
    return float(diff.mean()), float(low), float(high)
