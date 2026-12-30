"""The rest of a fantasy season, played out many times (P5, playoff and title odds). Pure.

One run: who is available (known byes and injuries, plus random new injuries), each team's
best available lineup every week, a score drawn from each starter's range, the standings, then
the playoff bracket. The share of runs in which something happens is its odds.

Every draw comes from a stream of its own, named by the seed, the player and the week, so the
same seed gives the same answer and moving a player between teams leaves his luck unchanged.

Nobody adds, drops or trades anyone, and every manager starts his best projected lineup.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from itertools import combinations

import numpy as np

from app.adapters.base import SeasonRules
from app.model.distribution import Calibration, apply_range, sample
from app.model.lineup import ELIGIBLE
from app.model.rest_of_season import LAST_NFL_WEEK
from app.model.value import best_lineup, starting_slots

RUNS = 10_000
STRENGTH_SD = 0.1  # how unsure we are of a team's level, tuned on 2022-2023 (replay)
NEVER = 1_000  # games: an absence that outlasts any season


class SimulationRefused(ValueError):
    """The league can't be simulated honestly; the message says why, in plain words."""


@dataclass(frozen=True)
class SimPlayer:
    player_id: int
    position: str
    points: Mapping[int, float]  # week -> points if he plays; 0 on a bye or while known out
    p_play: Mapping[int, float] = field(default_factory=dict)  # week -> chance, where below 1


@dataclass(frozen=True)
class SimTeam:
    team_id: int
    players: Sequence[SimPlayer]  # those who may start
    wins: int = 0
    losses: int = 0
    ties: int = 0
    points_for: float = 0.0
    division: int | None = None


@dataclass(frozen=True)
class InjuryRate:
    """How often a healthy player of one position is lost, and for how long (ADR-174)."""

    onset: float  # chance of missing the next game
    lengths: tuple[float, ...]  # chance an absence is 1, 2, ... games
    never_back: float  # chance he is not back this season


Game = tuple[int, int, int | None]  # week, home team, away team (None: a bye)
Result = tuple[int, int, float]  # one meeting: team, opponent, the team's result (1, 0.5, 0)


@dataclass(frozen=True)
class PlayoffGame:
    """One real game of the title bracket. Consolation and placing games are not listed."""

    round: int  # 1 = the first playoff round
    team: int
    opponent: int | None  # None: a bye
    winner: int | None  # None: not decided, or the platform hasn't said yet


@dataclass(frozen=True)
class Playoffs:
    """The real bracket so far, and the platform's final places where it names them."""

    games: Sequence[PlayoffGame]
    seeds: Mapping[int, int] = field(default_factory=dict)  # team id -> seed


@dataclass(frozen=True)
class GameOdds:
    week: int
    opponent: int
    win: float
    odds_if_win: float | None  # playoff odds in the runs where he wins it; None: he never does
    odds_if_loss: float | None


@dataclass(frozen=True)
class TeamOdds:
    playoffs: float
    bye: float
    title: float
    expected_wins: float
    seeds: tuple[float, ...]  # the chance of each final place, first place first
    games: tuple[GameOdds, ...]
    result: str | None = None  # settled for good: "champion", "knocked" out, or "missed"
    out_round: int | None = None  # the playoff round he lost in


# --------------------------------------------------------------------------- availability
def availability(
    points: np.ndarray,
    p_play: np.ndarray,
    rate: InjuryRate | None,
    u_play: np.ndarray,
    u_onset: np.ndarray,
    u_length: np.ndarray,
) -> np.ndarray:
    """Who plays, as (runs, weeks), for one player. `points` and `p_play` are per week; the
    `u_` arrays are uniform draws of shape (runs, weeks).

    A new injury can only start in a week he would otherwise play, so a player already out is
    not hurt again for the same weeks. An absence is counted in games: byes don't use it up.
    """
    runs = u_play.shape[0]
    out = np.zeros((runs, len(points)), dtype=bool)
    left = np.zeros(runs, dtype=int)  # games still to miss
    cumulative = None
    if rate is not None:
        cumulative = np.cumsum([*rate.lengths, rate.never_back])
        cumulative /= cumulative[-1]
    for week in range(len(points)):
        if points[week] <= 0:
            continue
        missing = left > 0
        left[missing] -= 1
        if rate is not None and cumulative is not None:
            hurt = ~missing & (u_onset[:, week] < rate.onset)
            index = np.searchsorted(cumulative, u_length[hurt, week], side="right")
            games = np.where(index >= len(rate.lengths), NEVER, index + 1)
            left[hurt] = games - 1
            missing = missing | hurt
        out[:, week] = ~missing & (u_play[:, week] < p_play[week])
    return out


# --------------------------------------------------------------------------- lineups
def _nested(sets: Sequence[frozenset[str]]) -> bool:
    """True when every two slot types either share nothing or one holds the other."""
    return all(not a & b or a <= b or b <= a for a, b in combinations(sets, 2))


def pick_lineups(
    slots: Sequence[str], positions: Sequence[str], points: np.ndarray, available: np.ndarray
) -> np.ndarray:
    """Who starts in each run: the best projected lineup of those available, as (runs, players).

    With nested slot types (the usual QB, RB, FLEX, SUPER_FLEX...), taking players from most to
    least points and giving each the narrowest open slot is exact, and works for all runs at
    once. Other mixes go to `best_lineup`, once for each distinct set of available players.
    """
    starting = starting_slots(slots)
    types = sorted({ELIGIBLE[s] for s in starting}, key=lambda t: (len(t), sorted(t)))
    started = np.zeros(available.shape, dtype=bool)
    if not _nested(types):
        patterns, inverse = np.unique(available, axis=0, return_inverse=True)
        chosen = np.zeros(patterns.shape, dtype=bool)
        for row, mask in enumerate(patterns):
            pairs = [
                (p, float(v) if m else 0.0) for p, v, m in zip(positions, points, mask, strict=True)
            ]
            chosen[row, list(best_lineup(starting, pairs)[1])] = True
        by_run: np.ndarray = chosen[inverse.ravel()]
        return by_run

    open_slots = np.zeros((len(available), len(types)), dtype=np.int16)
    for slot in starting:
        open_slots[:, types.index(ELIGIBLE[slot])] += 1
    for i in np.argsort(-points, kind="stable"):
        if points[i] <= 0:
            break
        waiting = available[:, i].copy()
        for t, eligible in enumerate(types):
            if positions[i] in eligible:
                take = waiting & (open_slots[:, t] > 0)
                open_slots[take, t] -= 1
                started[take, i] = True
                waiting &= ~take
    return started


# --------------------------------------------------------------------------- the season
def _playoff_weeks(rules: SeasonRules, teams: int) -> list[list[int]]:
    """The NFL weeks of each playoff round, first round first."""
    start, field_size = rules.playoff_week_start, rules.playoff_teams
    if start is None or field_size is None or not 2 <= field_size <= teams:
        raise SimulationRefused("this league has no playoffs we can read")
    rounds = math.ceil(math.log2(field_size))
    lengths = [2 if rules.playoff_round == "two_week_rounds" else 1] * rounds
    if rules.playoff_round == "two_week_final":
        lengths[-1] = 2
    if start + sum(lengths) - 1 > LAST_NFL_WEEK:
        raise SimulationRefused("this league's playoffs run past the NFL season")
    weeks, week = [], start
    for length in lengths:
        weeks.append(list(range(week, week + length)))
        week += length
    return weeks


def _remaining(
    teams: Sequence[int], schedule: Sequence[Game], rules: SeasonRules, current_week: int
) -> list[Game]:
    """The regular-season games still to play; refuses unless every team is in each week once."""
    assert rules.playoff_week_start is not None
    weeks = range(max(current_week, rules.start_week), rules.playoff_week_start)
    games = sorted((g for g in schedule if g[0] in weeks), key=lambda g: (g[0], g[1]))
    for week in weeks:
        playing = [t for w, home, away in games if w == week for t in (home, away) if t is not None]
        if sorted(playing) != list(teams):
            raise SimulationRefused(f"the schedule for week {week} doesn't match the teams")
    return games


def _team_scores(
    team: SimTeam,
    weeks: Sequence[int],
    slots: Sequence[str],
    calibration: Calibration,
    injuries: Mapping[str, InjuryRate],
    seed: int,
    runs: int,
) -> np.ndarray:
    """(runs, weeks): what the team's best available lineup scores."""
    players = sorted(team.players, key=lambda p: p.player_id)
    total = np.zeros((runs, len(weeks)))
    if not players:
        return total
    plays = np.zeros((len(players), runs, len(weeks)), dtype=bool)
    scores = np.zeros((len(players), runs, len(weeks)))
    points = np.array([[p.points.get(w, 0.0) for w in weeks] for p in players])
    for i, p in enumerate(players):
        u = np.zeros((3, runs, len(weeks)))
        fit = calibration.positions.get(p.position)
        floor = np.array([fit.floor if fit else 0.0])
        for k, week in enumerate(weeks):
            if points[i, k] <= 0:
                continue
            rng = np.random.default_rng([seed, p.player_id, week])
            u[:, :, k] = rng.random((3, runs))
            p10, p50, p90 = apply_range(float(points[i, k]), p.position, calibration)
            scores[i, :, k] = sample(
                np.array([p10]), np.array([p50]), np.array([p90]), floor, runs, rng
            )[:, 0]
        chance = np.array([p.p_play.get(w, 1.0) for w in weeks])
        plays[i] = availability(points[i], chance, injuries.get(p.position), u[0], u[1], u[2])
    positions = [p.position for p in players]
    for k in range(len(weeks)):
        started = pick_lineups(slots, positions, points[:, k], plays[:, :, k].T)
        total[:, k] = (started * scores[:, :, k].T).sum(axis=1)
    return total


def _standings(
    wins: np.ndarray,
    points_for: np.ndarray,
    head_to_head: tuple[np.ndarray, np.ndarray] | None,
    divisions: Sequence[int | None] | None,
) -> np.ndarray:
    """(runs, teams): team indices, first place first. Wins, then (if the league says so) the
    record among the teams level on wins, then points scored. With divisions, each division's
    leader comes ahead of everyone else."""
    runs, n = wins.shape
    among = np.zeros((runs, n))
    if head_to_head is not None:
        won, met = head_to_head
        level = (wins[:, :, None] == wins[:, None, :]) & ~np.eye(n, dtype=bool)
        games = (level * met).sum(axis=2)
        among = np.where(games > 0, (level * won).sum(axis=2) / np.maximum(games, 1), 0.5)
    # lexsort: the last key counts first
    order: np.ndarray = np.lexsort((-points_for, -among, -wins), axis=1)
    if divisions is None:
        return order
    rows = np.arange(runs)[:, None]
    place = np.empty((runs, n), dtype=int)
    place[rows, order] = np.arange(n)
    leader = np.zeros((runs, n), dtype=bool)
    for division in set(divisions):
        members = np.array([i for i, d in enumerate(divisions) if d == division])
        leader[rows[:, 0], members[place[:, members].argmin(axis=1)]] = True
    out: np.ndarray = np.lexsort((place, ~leader), axis=1)
    return out


def _bracket_places(size: int) -> list[int]:
    """Seeds in the order they sit in a fixed bracket: for 8, 1 8 4 5 2 7 3 6."""
    places = [1]
    while len(places) < size:
        pair_sum = 2 * len(places) + 1
        places = [seed for top in places for seed in (top, pair_sum - top)]
    return places


BRACKET_MISFIT = "this league's playoff bracket isn't one we can follow yet"
NO_RESULTS = "the playoff results aren't in yet"


def _advanced(games: Sequence[PlayoffGame], finished: int) -> list[PlayoffGame]:
    """The games with winners filled in where a later round says who went through: the platform
    can name a team there without ever marking the tie that sent him. Only for the first
    `finished` rounds: a platform may list later rounds while a game is still on."""
    out = []
    for g in games:
        if g.winner is None and g.opponent is not None and g.round <= finished:
            later = {t for n in games if n.round > g.round for t in (n.team, n.opponent)}
            through = [t for t in (g.team, g.opponent) if t in later]
            if len(through) == 1:
                g = replace(g, winner=through[0])
        out.append(g)
    return out


def real_results(
    playoffs: Playoffs,
    rules: SeasonRules,
    teams: Sequence[int],
    current_week: int,
    banked: Mapping[int, Mapping[int, float]],
) -> dict[int, tuple[str, int | None]]:
    """What the real bracket has already settled, whatever we make of its seeding: team ->
    (result, the round he lost in). A game is settled by the platform's winner, or by its scores
    once all its weeks are over."""
    if rules.playoff_week_start is None or current_week < rules.playoff_week_start:
        return {}
    try:
        rounds = _playoff_weeks(rules, len(teams))
    except SimulationRefused:
        return {}
    out: dict[int, tuple[str, int | None]] = {}
    # who is in: the platform's seeds, else whoever its bracket names
    field_size = rules.playoff_teams or 0
    named = {t for g in playoffs.games for t in (g.team, g.opponent) if t is not None}
    seeded = {t for t, seed in playoffs.seeds.items() if seed <= field_size}
    in_it = seeded | named  # a game he is in outranks a seed that says he missed
    if playoffs.seeds or playoffs.games:
        out = {t: ("missed", None) for t in teams if t not in in_it}
    finished = sum(weeks[-1] < current_week for weeks in rounds)
    for g in _advanced(playoffs.games, finished):
        if g.opponent is None or not 1 <= g.round <= len(rounds):
            continue
        winner = g.winner
        weeks = rounds[g.round - 1]
        sides = (g.team, g.opponent)
        # scores alone decide only under rules we know how to add up
        over = weeks[-1] < current_week and not rules.unsupported
        if winner is None and over and all(w in banked.get(t, {}) for t in sides for w in weeks):
            one, other = (sum(banked[t][w] for w in weeks) for t in sides)
            if one != other:
                winner = g.team if one > other else g.opponent
        if winner is None:
            continue
        loser = g.opponent if winner == g.team else g.team
        # still named further on (a commissioner put him through by hand): he is playing
        if not any(n.round > g.round and loser in (n.team, n.opponent) for n in playoffs.games):
            out[loser] = ("knocked", g.round)
        if g.round == len(rounds):
            out[winner] = ("champion", None)
    return out


def _champions(
    order: np.ndarray,
    field_size: int,
    round_scores: Sequence[np.ndarray],
    reseed: bool,
    real: Sequence[Sequence[tuple[int, int, int | None]]] = (),
    started: int = 0,
) -> np.ndarray:
    """The champion's team index in each run. A seed past the field is a bye; an exact tie
    goes to the better seed.

    `real`: per round, the bracket's games as (team, opponent, winner) by index. `started`: how
    many rounds have weeks already over, so the bracket must list all their games.
    """
    runs = len(order)
    size = 2 ** len(round_scores)
    rows = np.arange(runs)[:, None]
    start = range(1, size + 1) if reseed else _bracket_places(size)
    alive = np.tile(np.array(start), (runs, 1))  # seed numbers
    for number, scores in enumerate(round_scores):
        half = alive.shape[1] // 2
        if reseed:  # best left against worst left
            a, b = alive[:, :half], alive[:, ::-1][:, :half]
        else:
            a, b = alive[:, 0::2], alive[:, 1::2]
        high, low = np.minimum(a, b), np.maximum(a, b)
        team_high = order[rows, high - 1]
        team_low = order[rows, np.minimum(low, field_size) - 1]
        played = low <= field_size
        upset = played & (scores[rows, team_low] > scores[rows, team_high])
        listed = ~played
        for team, other, winner in real[number] if number < len(real) else ():
            high_is = (team_high == team) & (team_low == other) & played
            low_is = (team_high == other) & (team_low == team) & played
            if not (high_is | low_is).any(axis=1).all():
                raise SimulationRefused(BRACKET_MISFIT)
            listed |= high_is | low_is
            if winner is not None:
                upset = np.where(high_is, winner == other, upset)
                upset = np.where(low_is, winner == team, upset)
        if number < started and not listed.all():
            raise SimulationRefused(NO_RESULTS)
        alive = np.where(upset, low, high)
        if reseed:
            alive = np.sort(alive, axis=1)
    champions: np.ndarray = order[rows[:, 0], alive[:, 0] - 1]
    return champions


def simulate_season(
    teams: Sequence[SimTeam],
    schedule: Sequence[Game],
    slots: Sequence[str],
    rules: SeasonRules,
    current_week: int,
    calibration: Calibration,
    *,
    injuries: Mapping[str, InjuryRate] | None = None,
    played: Sequence[Result] = (),
    seed: int = 0,
    runs: int = RUNS,
    strength_sd: float = 0.0,
    playoffs: Playoffs | None = None,
    banked: Mapping[int, Mapping[int, float]] | None = None,
) -> dict[int, TeamOdds]:
    """Odds per team id, from `current_week` (not yet counted in any record) to the title.

    `played`: meetings already played, needed only for a head-to-head tiebreaker.
    `strength_sd`: how unsure we are of each team's level, as a share of its scores; one draw
    per team and run, the same all season.

    Once the playoffs start, `playoffs` is the real bracket and `banked` (team id -> week ->
    points) the scores of playoff weeks already over.
    """
    if rules.unsupported:
        raise SimulationRefused(f"we don't support this league's {rules.unsupported} yet")
    teams = sorted(teams, key=lambda t: t.team_id)
    ids = [t.team_id for t in teams]
    n = len(teams)
    playoff_rounds = _playoff_weeks(rules, n)
    assert rules.playoff_week_start is not None and rules.playoff_teams is not None
    under_way = current_week >= rules.playoff_week_start
    if current_week > rules.playoff_week_start and playoffs is None:
        raise SimulationRefused("the playoffs are already under way")
    games = _remaining(ids, schedule, rules, current_week)

    regular = sorted({g[0] for g in games})
    weeks = regular + [w for round_weeks in playoff_rounds for w in round_weeks]
    scores = np.zeros((runs, len(weeks), n))
    for i, team in enumerate(teams):
        total = _team_scores(team, weeks, slots, calibration, injuries or {}, seed, runs)
        if strength_sd:
            rng = np.random.default_rng([seed, team.team_id, 0])
            level = np.maximum(1.0 + strength_sd * rng.standard_normal(runs), 0.0)
            total *= level[:, None]
        scores[:, :, i] = total
        for k, week in enumerate(weeks):
            if week < current_week:  # over: what he really scored
                scores[:, k, i] = (banked or {}).get(team.team_id, {}).get(week, 0.0)

    index = {team_id: i for i, team_id in enumerate(ids)}
    wins = np.tile([t.wins + 0.5 * t.ties for t in teams], (runs, 1)).astype(float)
    points_for = np.tile([t.points_for for t in teams], (runs, 1)).astype(float)
    head_to_head = None
    if rules.tiebreaker == "head_to_head":
        won, met = np.zeros((runs, n, n)), np.zeros((n, n))
        for team_id, other, result in played:
            a, b = index[team_id], index[other]
            won[:, a, b] += result
            won[:, b, a] += 1 - result
            met[a, b] += 1
            met[b, a] += 1
        head_to_head = (won, met)

    mine: list[list[tuple[int, int, np.ndarray, np.ndarray]]] = [[] for _ in teams]
    for week, home, away in games:
        if away is None:
            continue
        k, h, a = weeks.index(week), index[home], index[away]
        home_score, away_score = scores[:, k, h], scores[:, k, a]
        home_wins, away_wins = home_score > away_score, away_score > home_score
        tie = 0.5 * (home_score == away_score)
        wins[:, h] += home_wins + tie
        wins[:, a] += away_wins + tie
        mine[h].append((week, a, home_wins, away_wins))
        mine[a].append((week, h, away_wins, home_wins))
        if head_to_head is not None:
            head_to_head[0][:, h, a] += home_wins + tie
            head_to_head[0][:, a, h] += away_wins + tie
            head_to_head[1][h, a] += 1
            head_to_head[1][a, h] += 1
    for week in regular:
        week_scores = scores[:, weeks.index(week), :]
        points_for += week_scores
        if rules.median_game:
            median = np.median(week_scores, axis=1)[:, None]
            wins += (week_scores > median) + 0.5 * (week_scores == median)

    divisions = [t.division for t in teams] if rules.divisions else None
    order = _standings(wins, points_for, head_to_head, divisions)
    if under_way and playoffs is not None and playoffs.seeds:
        if not set(ids) <= set(playoffs.seeds):
            raise SimulationRefused(BRACKET_MISFIT)
        by_seed = sorted(range(n), key=lambda i: playoffs.seeds[ids[i]])
        order = np.tile(by_seed, (runs, 1))
    place = np.empty_like(order)
    place[np.arange(runs)[:, None], order] = np.arange(n)
    field_size = rules.playoff_teams
    made = place < field_size
    byes = 2 ** len(playoff_rounds) - field_size
    round_scores = [
        scores[:, [weeks.index(w) for w in round_weeks], :].sum(axis=1)
        for round_weeks in playoff_rounds
    ]
    real: list[list[tuple[int, int, int | None]]] = [[] for _ in playoff_rounds]
    started = sum(round_weeks[0] < current_week for round_weeks in playoff_rounds)
    results: dict[int, tuple[str, int | None]] = {}
    if under_way and playoffs is not None:
        have = banked or {}
        finished = sum(round_weeks[-1] < current_week for round_weeks in playoff_rounds)
        for g in _advanced(playoffs.games, finished):
            if not 1 <= g.round <= len(real):
                continue
            named = [t for t in (g.team, g.opponent) if t is not None]
            if not all(made[:, index[t]].all() for t in named):
                raise SimulationRefused(BRACKET_MISFIT)
            if g.opponent is None:
                continue
            past = [w for w in playoff_rounds[g.round - 1] if w < current_week]
            if g.winner is None and any(w not in have.get(t, {}) for t in named for w in past):
                raise SimulationRefused(NO_RESULTS)
            over = playoff_rounds[g.round - 1][-1] < current_week
            if (
                g.winner is None
                and over
                and len({sum(have[t][w] for w in past) for t in named}) < 2
            ):
                raise SimulationRefused(NO_RESULTS)  # level and unmarked: not ours to decide
            winner = None if g.winner is None else index[g.winner]
            real[g.round - 1].append((index[g.team], index[g.opponent], winner))
        results = real_results(playoffs, rules, ids, current_week, have)
    champions = _champions(order, field_size, round_scores, rules.playoff_reseed, real, started)

    out = {}
    for i, team_id in enumerate(ids):
        in_it = made[:, i]
        status, lost_in = results.get(team_id, (None, None))
        if under_way and not in_it.any():
            status, lost_in = "missed", None
        out[team_id] = TeamOdds(
            result=status,
            out_round=lost_in,
            playoffs=float(in_it.mean()),
            bye=float((place[:, i] < byes).mean()),
            title=float((champions == i).mean()),
            expected_wins=float(wins[:, i].mean()),
            seeds=tuple(float((place[:, i] == s).mean()) for s in range(n)),
            games=tuple(
                GameOdds(
                    week=week,
                    opponent=ids[other],
                    win=float(won_it.mean()),
                    odds_if_win=float(in_it[won_it].mean()) if won_it.any() else None,
                    odds_if_loss=float(in_it[lost_it].mean()) if lost_it.any() else None,
                )
                for week, other, won_it, lost_it in mine[i]
            ),
        )
    return out
