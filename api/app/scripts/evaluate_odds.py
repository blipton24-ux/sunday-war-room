"""Are the playoff odds true? Replays past seasons and checks them (P5 step 4, ADR-171/174/176).

    python -m app.scripts.evaluate_odds project --runs-dir /runs/odds     # walk-forward projections
    python -m app.scripts.evaluate_odds tune --runs-dir /runs/odds        # 2022-2023 only
    python -m app.scripts.evaluate_odds check --runs-dir /runs/odds       # 2024-2025, held out
    python -m app.scripts.evaluate_odds real --runs-dir /runs/odds --rules /runs/rules.json
    python -m app.scripts.evaluate_odds report --runs-dir /runs/odds --report <file>

Fixed before any result was seen (the gate):

* **Held out:** 2024 and 2025. **Tuned on:** 2022 and 2023 only.
* **Practice leagues:** 100 a season, half of 12 teams with 6 playoff places, half of 10 with 4,
  half PPR, QB/2RB/2WR/TE/FLEX/K/DEF and 6 bench, drafted from week 1's projections; regular
  season weeks 1-14, one-week playoff rounds from week 15. Odds before each of weeks 1-14.
  Real scores decide: each team starts its best projected lineup among those who played.
  A second copy of every league makes a simple add and drop each week.
* **Projections:** the ML model, retrained before weeks 1, 5, 9 and 13 (ADR-065), each week
  projected with only what was known then. Ranges are fitted on 2022-2023, injury rates on
  2013-2023.
* **Tuned:** only the uncertainty about team strength, from STRENGTH_SDS: the lowest playoff
  Brier score on 2022-2023, both copies pooled.
* **The two simple guesses:** a coin flip for every game left; and current standings, as the
  share of 2022-2023 teams in that place in that week who made it (the hard version, "in a
  place now = certain", is reported too).
* **Pass**, on 2024-2025, leagues with no moves:
  1. playoff Brier below both guesses, the whole 95% interval of each difference below zero
     (resampling leagues), and below both in each season on its own;
  2. every ten-point band with 200+ team-weeks from 30+ leagues happened within 10 points of
     what was said;
  3. title Brier below both guesses.
  The leagues with moves, the owner's leagues and the rest are reported, not gated on.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import pickle
import time
from collections.abc import Mapping, Sequence
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import select

from app.adapters.base import SeasonRules
from app.db.models import League, Matchup, Player, RosterEntry, Team
from app.db.session import get_engine, get_sessionmaker
from app.model.distribution import BANDED_POSITIONS, Calibration, fit_calibration
from app.model.injury_rates import load_injury_rates
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.project import PRACTICE_NAME, play_rate
from app.model.ml.rest_of_season import ml_rest_of_season
from app.model.ml.team import train_with_team
from app.model.ml.walk_forward import RETRAIN_WEEKS, blocks
from app.model.odds_eval import (
    bootstrap_difference,
    brier,
    coin_flip_odds,
    player_pool,
    reliability,
    round_robin,
    season_outcome,
    snake_draft,
    started_points,
    weekly_moves,
)
from app.model.rest_of_season import Horizon
from app.model.scoring import REFERENCE_RULES
from app.model.season_sim import Result, SimPlayer, SimTeam, simulate_season
from app.services.history import scored_history

TUNE, HELD = (2022, 2023), (2024, 2025)
STRENGTH_SDS = (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)
FIRST_TRAINING_SEASON = 2016
LEAGUES = {"tune": 60, "check": 100}
RUNS = {"tune": 1000, "check": 2000}
SHAPES = ((12, 6), (10, 4))  # teams, playoff places
SLOTS = ("QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN", "BN", "BN")
LIMITS = {"QB": 2, "RB": 5, "WR": 5, "TE": 1, "K": 1, "DEF": 1}
REGULAR, FIRST_PLAYOFF, LAST_WEEK = range(1, 15), 15, 17


# --------------------------------------------------------------------------- projections
def statuses(data: ModelData, season: int, week: int) -> dict[str, tuple[str, str]]:
    """gsis_id -> (what the app would have shown: "ir" or the game designation, last practice)."""
    rows = data.injuries[(data.injuries["season"] == season) & (data.injuries["week"] == week)]
    out = {}
    for r in rows.to_dict("records"):
        reserve = r["roster_status"] == "RES"
        report = r["report_status"] if isinstance(r["report_status"], str) else ""
        status = "ir" if reserve else report.lower()
        if status:
            practice = PRACTICE_NAME.get(str(r["practice_status"]), "")
            out[str(r["gsis_id"])] = (status, practice)
    return out


def project_season(job: tuple[int, dict[str, dict[str, float]], Path]) -> str:
    """Every week's rest-of-season projection for one season, as it would have been made then."""
    season, formats, path = job
    if path.exists():
        return f"{season} cached"
    started = time.time()

    async def load() -> ModelData:
        async with get_sessionmaker()() as db:
            data = await load_model_data(db, list(range(FIRST_TRAINING_SEASON, season + 1)))
        await get_engine().dispose()
        return data

    data = asyncio.run(load())
    games = data.games[data.games["season"] == season]
    schedule: dict[int, dict[str, str]] = {}
    for g in games.to_dict("records"):
        week = schedule.setdefault(int(g["week"]), {})
        week[g["home"]], week[g["away"]] = g["away"], g["home"]
    tiers = data.depth[data.depth["season"] == season]
    last_start = LAST_WEEK if season in (*TUNE, *HELD) else REGULAR[-1]  # 2026 is unfinished
    weeks_out: dict[int, dict[str, Any]] = {}
    for group in blocks(range(1, last_start + 1), RETRAIN_WEEKS):
        models = train_with_team(data, FIRST_TRAINING_SEASON, season, upto=(season, group[0]))
        for start in group:
            pool = player_pool(data.stats, season, start)
            known = statuses(data, season, start)
            tier = dict(zip(*(tiers[tiers["week"] == start][c] for c in ("gsis_id", "depth_tier")),
                            strict=True))  # fmt: skip
            targets = pool.copy()
            targets["injury_status"] = pd.Series(
                [known[p][0] if p in known else None for p in pool["gsis_id"]], dtype=object
            )
            targets["depth_chart_order"] = pd.Series(
                [tier.get(p) for p in pool["gsis_id"]], dtype=object
            )
            weeks = tuple(range(start, LAST_WEEK + 1))
            horizon = Horizon(weeks, dict.fromkeys(weeks, 1.0), frozenset())
            points = {}
            for name, rules in formats.items():
                out = ml_rest_of_season(models, data, targets, season, horizon, schedule, rules)
                points[name] = {
                    g: {w["week"]: w["points"] for w in weekly}
                    for g, weekly in zip(out["gsis_id"], out["weekly"], strict=True)
                }
            positions = dict(zip(pool["gsis_id"], pool["position"], strict=True))
            chance = {
                p: play_rate(models.play_rates, positions[p], status, tier.get(p) == 1, practice)
                for p, (status, practice) in known.items()
                if status in ("questionable", "doubtful") and p in positions
            }
            weeks_out[start] = {
                "points": points,
                "p_play": chance,
                "positions": positions,
                "teams": dict(zip(pool["gsis_id"], pool["team"], strict=True)),
                "status": {p: s for p, (s, _) in known.items()},
                "tier": tier,
            }
        print(f"{season} weeks {group[0]}-{group[-1]}: {(time.time() - started) / 60:.1f} min",
              flush=True)  # fmt: skip
    played = data.stats[data.stats["season"] == season]
    actual = {}
    for name, rules in formats.items():
        scored = scored_history(played, rules)
        actual[name] = {
            int(g["week"].iloc[0]): dict(zip(g["gsis_id"], g["points"], strict=True))
            for _, g in scored.groupby("week")
        }
    path.write_bytes(pickle.dumps({"weeks": weeks_out, "actual": actual}))
    return f"{season} done in {(time.time() - started) / 60:.1f} min"


@lru_cache(maxsize=4)
def load_season(runs_dir: Path, season: int) -> dict[str, Any]:
    out: dict[str, Any] = pickle.loads((runs_dir / f"proj-{season}.pkl").read_bytes())
    return out


@lru_cache(maxsize=4)
def ranges(runs_dir: Path, fmt: str = "half") -> Calibration:
    """Ranges fitted on the tuning seasons' week-ahead projections of players who played."""
    rows = []
    for season in TUNE:
        season_data = load_season(runs_dir, season)
        for week, now in season_data["weeks"].items():
            actual = season_data["actual"][fmt][week]
            rows += [
                (now["positions"][p], weekly[week], actual[p])
                for p, weekly in now["points"][fmt].items()
                if p in actual and weekly.get(week, 0.0) > 0
            ]
    frame = pd.DataFrame(rows, columns=["position", "proj", "actual"])
    return fit_calibration(frame, "replay", "2022-2023 replay", BANDED_POSITIONS)


# --------------------------------------------------------------------------- practice leagues
def sim_teams(
    now: Mapping[str, Any],
    week: int,
    rosters: Sequence[Sequence[str]],
    number: Mapping[str, int],
    record: Sequence[tuple[float, float]],
    fmt: str = "half",
    divisions: Sequence[int | None] | None = None,
) -> list[SimTeam]:
    """The simulation's input, from one week's projections. `record`: (wins, points) so far."""
    points = now["points"][fmt]
    teams = []
    for t, roster in enumerate(rosters):
        players = [
            SimPlayer(
                number[p],
                now["positions"][p],
                points[p],
                {week: now["p_play"][p]} if p in now["p_play"] else {},
            )
            for p in roster
            if p in points
        ]
        wins, scored = record[t]
        teams.append(
            SimTeam(
                t + 1,
                players,
                wins=int(wins),
                ties=round((wins % 1) * 2),
                points_for=scored,
                division=divisions[t] if divisions else None,
            )
        )
    return teams


def standings_so_far(
    scores: Sequence[Mapping[int, float]],
    schedule: Sequence[tuple[int, int, int | None]],
    week: int,
) -> tuple[list[tuple[float, float]], list[Result]]:
    """(wins, points) per team and the meetings played, before `week`. Teams are numbered 1.."""
    wins = [0.0] * len(scores)
    played: list[Result] = []
    for w, home, away in schedule:
        if w >= week or away is None:
            continue
        a, b = scores[home - 1][w], scores[away - 1][w]
        result = 1.0 if a > b else 0.0 if b > a else 0.5
        wins[home - 1] += result
        wins[away - 1] += 1 - result
        played.append((home, away, result))
    points = [sum(v for w, v in s.items() if w < week) for s in scores]
    return list(zip(wins, points, strict=True)), played


def practice_league(
    season_data: Mapping[str, Any], season: int, i: int, moves: bool
) -> tuple[dict[int, list[list[str]]], list[dict[int, float]], list[Any], SeasonRules]:
    """(rosters by week, real score by team and week, schedule, rules) of practice league `i`."""
    size, places = SHAPES[i % len(SHAPES)]
    rng = np.random.default_rng([2026, season, i])
    first = season_data["weeks"][1]
    value = {p: sum(weekly.values()) for p, weekly in first["points"]["half"].items()}
    players = pd.DataFrame(
        {"gsis_id": list(value), "value": list(value.values()),
         "position": [first["positions"][p] for p in value]}
    )  # fmt: skip
    rosters = snake_draft(players, size, LIMITS, rng)
    schedule = round_robin(range(1, size + 1), REGULAR, rng)
    rules = SeasonRules(playoff_week_start=FIRST_PLAYOFF, playoff_teams=places)

    by_week: dict[int, list[list[str]]] = {}
    scores: list[dict[int, float]] = [{} for _ in range(size)]
    for week in range(1, LAST_WEEK + 1):
        now = season_data["weeks"][week]
        if moves and week > 1:
            worth = {p: sum(x.values()) for p, x in now["points"]["half"].items()}
            record, _ = standings_so_far(scores, schedule, week)
            worst_first = sorted(range(size), key=lambda t: record[t])
            positions = first["positions"] | now["positions"]
            rosters = weekly_moves(rosters, positions, worth, worst_first)
        by_week[week] = rosters
        projected = {p: x.get(week, 0.0) for p, x in now["points"]["half"].items()}
        actual = season_data["actual"]["half"][week]
        for t, roster in enumerate(rosters):
            known = [p for p in roster if p in now["positions"]]
            scores[t][week] = started_points(SLOTS, known, now["positions"], projected, actual)
    return by_week, scores, schedule, rules


def replay_league(job: tuple[str, int, int, bool, float, str]) -> list[dict[str, Any]]:
    """One practice league, odds before each regular-season week, beside what happened."""
    stage, season, i, moves, chosen_sd, runs_dir_name = job
    runs_dir = Path(runs_dir_name)
    season_data = load_season(runs_dir, season)
    calibration = ranges(runs_dir)
    injuries = load_injury_rates()
    by_week, scores, schedule, rules = practice_league(season_data, season, i, moves)
    size = len(scores)
    made, champion = season_outcome({t + 1: s for t, s in enumerate(scores)}, schedule, rules)
    number = {p: n for n, p in enumerate(sorted(season_data["weeks"][LAST_WEEK]["positions"]))}
    for now in season_data["weeks"].values():
        for p in now["positions"]:
            number.setdefault(p, len(number))
    sds = STRENGTH_SDS if stage == "tune" else (chosen_sd,)
    out = []
    for week in REGULAR:
        now = season_data["weeks"][week]
        record, played = standings_so_far(scores, schedule, week)
        teams = sim_teams(now, week, by_week[week], number, record)
        seed = season * 100_000 + i * 100 + week
        common: dict[str, Any] = {"seed": seed, "runs": RUNS[stage], "played": played}
        args = (teams, schedule, SLOTS, rules, week, calibration)
        odds = {
            sd: simulate_season(*args, injuries=injuries, strength_sd=sd, **common) for sd in sds
        }
        extra = {}
        if stage == "check":
            extra["noinj"] = simulate_season(*args, strength_sd=chosen_sd, **common)
            coin = coin_flip_odds(
                {t + 1: (w, pts, None) for t, (w, pts) in enumerate(record)},
                schedule, rules, week, runs=RUNS[stage], seed=seed,
            )  # fmt: skip
        order = sorted(range(size), key=lambda t: (-record[t][0], -record[t][1], t))
        for t in range(size):
            row: dict[str, Any] = {
                "season": season, "moves": moves, "league": f"{season}-{i}", "week": week,
                "team": t + 1, "size": size, "places": rules.playoff_teams,
                "rank": order.index(t) + 1 if week > 1 else 0,
                "y": int(t + 1 in made), "y_title": int(t + 1 == champion),
            }  # fmt: skip
            for sd in sds:
                row[f"p_{sd}"] = odds[sd][t + 1].playoffs
                row[f"t_{sd}"] = odds[sd][t + 1].title
            if stage == "check":
                row["p_noinj"] = extra["noinj"][t + 1].playoffs
                row["t_noinj"] = extra["noinj"][t + 1].title
                row["p_coin"], row["t_coin"] = coin[t + 1]
            out.append(row)
    return out


def replay_job(
    job: tuple[str, int, int, bool, float, str],
) -> tuple[tuple[str, int, int, bool, float, str], list[dict[str, Any]]]:
    return job, replay_league(job)


def replay(stage: str, runs_dir: Path, sd: float, jobs: int) -> pd.DataFrame:
    seasons = TUNE if stage == "tune" else HELD
    work = [
        (stage, season, i, moves, sd, str(runs_dir))
        for season in seasons
        for moves in (False, True)
        for i in range(LEAGUES[stage])
    ]
    # each league is saved as it finishes, so a stopped run carries on where it was
    parts = runs_dir / f"{stage}-parts"
    parts.mkdir(exist_ok=True)

    def part(job: tuple[str, int, int, bool, float, str]) -> Path:
        return parts / f"{job[1]}-{job[2]}-{int(job[3])}-{job[4]}.pkl"

    waiting = [job for job in work if not part(job).exists()]
    started = time.time()
    with Pool(jobs) as pool:
        for done, (job, result) in enumerate(pool.imap_unordered(replay_job, waiting), 1):
            pd.DataFrame(result).to_pickle(part(job))
            if done % 20 == 0:
                print(f"{done}/{len(waiting)} leagues, {(time.time() - started) / 60:.1f} min",
                      flush=True)  # fmt: skip
    rows = pd.concat([pd.read_pickle(part(job)) for job in work], ignore_index=True)
    frame: pd.DataFrame = rows.sort_values(["season", "moves", "league", "week", "team"])
    frame.to_pickle(runs_dir / f"{stage}.pkl")
    return frame


def chosen_sd(tune: pd.DataFrame) -> float:
    scores = {sd: brier(tune[f"p_{sd}"].to_numpy(), tune["y"].to_numpy()) for sd in STRENGTH_SDS}
    for sd, value in scores.items():
        print(f"team-strength sd {sd:.2f}: tuning playoff Brier {value:.5f}")
    return min(scores, key=lambda sd: (scores[sd], sd))


# --------------------------------------------------------------------------- the owner's leagues
async def real_leagues() -> list[dict[str, Any]]:
    async with get_sessionmaker()() as db:
        players = {p.id: p.gsis_id or f"player:{p.id}" for p in await db.scalars(select(Player))}
        out = []
        for lg in await db.scalars(select(League).order_by(League.id)):
            teams = list(await db.scalars(
                select(Team).where(Team.league_id == lg.id).order_by(Team.id)))  # fmt: skip
            entries = await db.execute(
                select(RosterEntry.team_id, RosterEntry.week, RosterEntry.player_id,
                       RosterEntry.slot, RosterEntry.is_starter)
                .where(RosterEntry.team_id.in_([t.id for t in teams]))
            )  # fmt: skip
            matchups = list(await db.scalars(select(Matchup).where(Matchup.league_id == lg.id)))
            out.append(
                {
                    "id": lg.id,
                    "scoring": lg.scoring_rules,
                    "slots": lg.roster_slots,
                    "rules": lg.season_rules,
                    "teams": [t.id for t in teams],
                    "entries": [(t, w, players[p], s, st) for t, w, p, s, st in entries],
                    "matchups": [
                        (m.week, m.home_team_id, m.away_team_id, m.home_score, m.away_score)
                        for m in matchups
                    ],
                }
            )
    await get_engine().dispose()
    return out


def replay_real(runs_dir: Path, rules_file: Path, sd: float) -> pd.DataFrame:
    """Weeks 1-14 of each saved league, odds before each week against who really made it."""
    leagues = asyncio.run(real_leagues())
    extra = json.loads(rules_file.read_text(encoding="utf-8"))
    formats = {f"league{n}": lg["scoring"] for n, lg in enumerate(leagues)}
    path = runs_dir / "proj-2026.pkl"
    print(project_season((2026, formats, path)))
    season_data = load_season(runs_dir, 2026)
    injuries = load_injury_rates()
    rows = []
    for n, lg in enumerate(leagues):
        fmt, label = f"league{n}", "ABC"[n]
        calibration = ranges(runs_dir)
        number_of = {t: i + 1 for i, t in enumerate(lg["teams"])}
        more = extra.get(str(lg["id"]), {})
        divisions = [more["teams"][str(t)]["division"] for t in lg["teams"]] if more else None
        rules = SeasonRules(
            playoff_week_start=lg["rules"]["playoff_week_start"],
            playoff_teams=lg["rules"]["playoff_teams"],
            tiebreaker=more.get("tiebreaker", "points_for"),
            divisions=len(set(divisions)) if divisions else 0,
            playoff_reseed=more.get("reseed", False),
        )
        scores: list[dict[int, float]] = [{} for _ in lg["teams"]]
        schedule = []
        for week, home, away, home_score, away_score in sorted(lg["matchups"], key=lambda m: m[:2]):
            if week >= rules.playoff_week_start:
                continue
            h, a = number_of[home], number_of[away] if away else None
            schedule.append((week, h, a))
            scores[h - 1][week] = home_score or 0.0
            if a:
                scores[a - 1][week] = away_score or 0.0
        _, played_all = standings_so_far(scores, schedule, FIRST_PLAYOFF)
        # who the standings code says made it, from the real scores
        made, _ = season_outcome(
            {t + 1: s | dict.fromkeys(range(FIRST_PLAYOFF, LAST_WEEK + 1), 1.0)
             for t, s in enumerate(scores)},
            schedule, rules,
            divisions={t + 1: d for t, d in enumerate(divisions)} if divisions else None,
            played=played_all,
        )  # fmt: skip
        if more:  # the platform's final places are the outcome; never an input
            truth = {
                number_of[int(t)] for t, v in more["teams"].items()
                if v["seed"] <= rules.playoff_teams
            }  # fmt: skip
            print(f"League {label}: standings code and platform agree on the playoff field: "
                  f"{made == truth}")  # fmt: skip
        else:
            truth = made
        rosters: dict[int, list[list[str]]] = {}
        best: list[dict[int, float]] = [{} for _ in lg["teams"]]
        real: list[dict[int, float]] = [{} for _ in lg["teams"]]
        for week in REGULAR:
            now = season_data["weeks"][week]
            rosters[week] = [
                [p for t, w, p, slot, _ in lg["entries"] if t == team and w == week
                 and slot != "TAXI"]
                for team in lg["teams"]
            ]  # fmt: skip
            projected = {p: x.get(week, 0.0) for p, x in now["points"][fmt].items()}
            actual = season_data["actual"][fmt][week]
            for i, team in enumerate(lg["teams"]):
                known = [p for p in rosters[week][i] if p in now["positions"]]
                best[i][week] = started_points(
                    lg["slots"], known, now["positions"], projected, actual
                )
                real[i][week] = sum(
                    actual.get(p, 0.0) for t, w, p, _, starter in lg["entries"]
                    if t == team and w == week and starter
                )  # fmt: skip
        number = {
            p: i for i, p in enumerate(
                sorted({p for now in season_data["weeks"].values() for p in now["positions"]}))
        }  # fmt: skip
        for week in REGULAR:
            now = season_data["weeks"][week]
            record, played = standings_so_far(scores, schedule, week)
            teams = sim_teams(now, week, rosters[week], number, record, fmt, divisions)
            args = (teams, schedule, lg["slots"], rules, week, calibration)
            common: dict[str, Any] = {"seed": week, "runs": 10_000, "played": played,
                                      "injuries": injuries, "strength_sd": sd}  # fmt: skip
            odds = simulate_season(*args, **common)
            # variant: each team scores the share of its best lineup it has managed so far
            scaled = []
            for i, team_in in enumerate(teams):
                got = sum(real[i][w] for w in range(1, week))
                could = sum(best[i][w] for w in range(1, week))
                typical = could / (week - 1) if week > 1 else 100.0
                share = (got + 4 * typical) / (could + 4 * typical)
                scaled.append(SimTeam(
                    team_in.team_id,
                    [SimPlayer(p.player_id, p.position,
                               {k: v * share for k, v in p.points.items()}, p.p_play)
                     for p in team_in.players],
                    team_in.wins, team_in.losses, team_in.ties, team_in.points_for,
                    team_in.division,
                ))  # fmt: skip
            managed = simulate_season(scaled, *args[1:], **common)
            coin = coin_flip_odds(
                {t + 1: (w, pts, divisions[t] if divisions else None)
                 for t, (w, pts) in enumerate(record)},
                schedule, rules, week, runs=10_000,
            )  # fmt: skip
            order = sorted(range(len(record)), key=lambda t: (-record[t][0], -record[t][1], t))
            for t in range(len(record)):
                rows.append({
                    "league": label, "week": week, "team": t + 1, "size": len(record),
                    "places": rules.playoff_teams,
                    "rank": order.index(t) + 1 if week > 1 else 0, "y": int(t + 1 in truth),
                    "p": odds[t + 1].playoffs, "p_managed": managed[t + 1].playoffs,
                    "p_coin": coin[t + 1][0],
                    "left": best[t][week] - real[t][week], "best": best[t][week],
                })  # fmt: skip
    frame = pd.DataFrame(rows)
    frame.to_pickle(runs_dir / "real.pkl")
    return frame


# --------------------------------------------------------------------------- report
def standings_guess(tune: pd.DataFrame, frame: pd.DataFrame, outcome: str) -> np.ndarray:
    """The share of tuning teams in this place in this week (and league size) with the
    outcome, leaning a little on the plain share of places."""
    counts = {
        key: (float(g[outcome].sum()), len(g)) for key, g in tune.groupby(["size", "week", "rank"])
    }
    out = np.zeros(len(frame))
    for i, r in enumerate(frame[["size", "week", "rank", "places"]].to_dict("records")):
        base = (1.0 if outcome == "y_title" else float(r["places"])) / float(r["size"])
        hits, n = counts.get((r["size"], r["week"], r["rank"]), (0.0, 0))
        out[i] = (hits + 2 * base) / (n + 2)
    return out


def interval(a: pd.Series, b: pd.Series, y: pd.Series, league: pd.Series) -> str:
    change, low, high = bootstrap_difference(
        a.to_numpy(), b.to_numpy(), y.to_numpy(), league.to_numpy()
    )
    return f"{change:+.4f} ({low:+.4f} to {high:+.4f})"


def band_table(p: pd.Series, y: pd.Series, league: pd.Series) -> list[str]:
    lines = ["| Said | Team-weeks | Leagues | Mean said | Happened |", "|---|---|---|---|---|"]
    for r in reliability(p.to_numpy(), y.to_numpy(), league.to_numpy()).to_dict("records"):
        band = int(r["band"])
        lines.append(
            f"| {band * 10}-{band * 10 + 10}% | {int(r['rows']):,} | {int(r['leagues'])} "
            f"| {r['said']:.1%} | {r['happened']:.1%} |"
        )
    return lines


def render(tune: pd.DataFrame, check: pd.DataFrame, real: pd.DataFrame, sd: float) -> str:
    check = check.copy()
    check["p"], check["t"] = check[f"p_{sd}"], check[f"t_{sd}"]
    check["p_rank"] = standings_guess(tune, check, "y")
    check["t_rank"] = standings_guess(tune, check, "y_title")
    now_in = np.where(check["rank"] == 0, check["places"] / check["size"],
                      (check["rank"] <= check["places"]).astype(float))  # fmt: skip
    check["p_hard"] = now_in
    lines: list[str] = []
    gates: dict[str, bool] = {}
    for moves, g in check.groupby("moves"):
        title = "with a weekly add and drop" if moves else "no moves (the gate)"
        lines += [f"## Held-out 2024-2025: {title}", "",
                  f"{g['league'].nunique()} leagues, {g.groupby(['league', 'team']).ngroups:,} "
                  f"teams, {len(g):,} team-weeks.", "",
                  "| Playoff Brier (lower is better) | All | 2024 | 2025 | Odds minus it (95%, by "
                  "league) |", "|---|---|---|---|---|"]  # fmt: skip
        for label, col in (("These odds", "p"), ("Without future injuries", "p_noinj"),
                           ("Coin flips", "p_coin"), ("Current standings", "p_rank"),
                           ("Standings, hard yes/no", "p_hard")):  # fmt: skip
            cells = [brier(x[col].to_numpy(), x["y"].to_numpy())
                     for x in (g, *(g[g["season"] == s] for s in HELD))]  # fmt: skip
            diff = "-" if col == "p" else interval(g["p"], g[col], g["y"], g["league"])
            lines.append(f"| {label} | " + " | ".join(f"{c:.4f}" for c in cells) + f" | {diff} |")
        lines += ["", "| Title Brier | All | Odds minus it (95%) |", "|---|---|---|"]
        for label, col in (("These odds", "t"), ("Without future injuries", "t_noinj"),
                           ("Coin flips", "t_coin"), ("Current standings", "t_rank")):  # fmt: skip
            diff = "-" if col == "t" else interval(g["t"], g[col], g["y_title"], g["league"])
            value = brier(g[col].to_numpy(), g["y_title"].to_numpy())
            lines.append(f"| {label} | {value:.4f} | {diff} |")
        lines += ["", "Playoff odds by band:", "", *band_table(g["p"], g["y"], g["league"]),
                  "", "Title odds by band:", "",
                  *band_table(g["t"], g["y_title"], g["league"]), "",
                  "Playoff Brier by week (odds / coin flips / standings):", "",
                  "| Week | Odds | Coin flips | Standings |", "|---|---|---|---|"]  # fmt: skip
        for week, w in g.groupby("week"):
            lines.append(f"| {week} | " + " | ".join(
                f"{brier(w[c].to_numpy(), w['y'].to_numpy()):.4f}"
                for c in ("p", "p_coin", "p_rank")) + " |")  # fmt: skip
        lines.append("")
        if not moves:
            better = []
            for col in ("p_coin", "p_rank"):
                _, _, high = bootstrap_difference(
                    g["p"].to_numpy(), g[col].to_numpy(), g["y"].to_numpy(), g["league"].to_numpy()
                )
                better.append(high < 0 and all(
                    brier(x["p"].to_numpy(), x["y"].to_numpy())
                    < brier(x[col].to_numpy(), x["y"].to_numpy())
                    for x in (g[g["season"] == s] for s in HELD)))  # fmt: skip
            table = reliability(g["p"].to_numpy(), g["y"].to_numpy(), g["league"].to_numpy())
            big = table[(table["rows"] >= 200) & (table["leagues"] >= 30)]
            gates["1. beats both guesses on playoffs"] = all(better)
            gates["2. every band within 10 points"] = bool(
                ((big["said"] - big["happened"]).abs() <= 0.10).all()
            )
            gates["3. beats both guesses on titles"] = all(
                brier(g["t"].to_numpy(), g["y_title"].to_numpy())
                < brier(g[c].to_numpy(), g["y_title"].to_numpy())
                for c in ("t_coin", "t_rank")
            )
    lines += switch_line(check[~check["moves"]], "no moves")
    lines += switch_line(check[check["moves"]], "weekly moves")
    lines += real_section(real, tune)
    verdict = "PASS" if all(gates.values()) else "FAIL"
    head = ["# Playoff odds replay", "", f"**Gate: {verdict}.**", ""]
    head += [f"* {name}: {'yes' if ok else 'NO'}" for name, ok in gates.items()]
    head += ["", f"Team-strength uncertainty chosen on 2022-2023: {sd:.2f}. Tuning playoff Brier: "
             + ", ".join(f"{s:.2f}: {brier(tune[f'p_{s}'].to_numpy(), tune['y'].to_numpy()):.4f}"
                         for s in STRENGTH_SDS) + ".", ""]  # fmt: skip
    return "\n".join(head + lines) + "\n"


def switch_line(g: pd.DataFrame, label: str) -> list[str]:
    """What happens to teams once their playoff odds pass a line."""
    lines = [f"## The switch to title odds ({label})", "",
             "| Line | Teams that reach it | First week (median) | Then missed | Fell back under "
             "it |", "|---|---|---|---|---|"]  # fmt: skip
    for line in (0.65, 0.70, 0.75, 0.80, 0.85):
        weeks, missed, fell = [], [], []
        for _, team in g.sort_values("week").groupby(["league", "team"]):
            over = team[team["p"] >= line]
            if over.empty:
                continue
            first = int(over["week"].iloc[0])
            weeks.append(first)
            missed.append(1 - int(team["y"].iloc[0]))
            fell.append(bool((team[team["week"] > first]["p"] < line).any()))
        lines.append(f"| {line:.0%} | {len(weeks):,} | {np.median(weeks):.0f} | "
                     f"{np.mean(missed):.1%} | {np.mean(fell):.1%} |")  # fmt: skip
    return [*lines, ""]


def real_section(real: pd.DataFrame, tune: pd.DataFrame) -> list[str]:
    real = real.copy()
    real["p_rank"] = standings_guess(tune, real, "y")
    lines = ["## The three saved leagues (weeks 1-14 of 2026)", "",
             f"Three leagues, {real.groupby(['league', 'team']).ngroups} teams, {len(real)} "
             "team-weeks: enough to catch a large mistake, not to measure accuracy. Titles are "
             "not decided yet, so only playoff odds are scored.", "",
             "| Playoff Brier | Odds | Scaled by each manager's lineups so far | Coin flips | "
             "Standings |", "|---|---|---|---|---|"]  # fmt: skip
    for label, g in [*((f"League {n}", g) for n, g in real.groupby("league")), ("All", real)]:
        lines.append(f"| {label} | " + " | ".join(
            f"{brier(g[c].to_numpy(), g['y'].to_numpy()):.4f}"
            for c in ("p", "p_managed", "p_coin", "p_rank")) + " |")  # fmt: skip
    left = real.groupby("league")[["left", "best"]].mean()
    lines += ["", "Points a team left on the bench each week, against its best projected lineup:",
              ""]  # fmt: skip
    lines += [f"* League {n}: {r['left']:.1f} of {r['best']:.1f}" for n, r in left.iterrows()]
    lines += ["", "Playoff odds by band:", "", *band_table(real["p"], real["y"], real["league"]),
              ""]  # fmt: skip
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["project", "tune", "check", "real", "report"])
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=4, help="processes (CPU threads)")
    parser.add_argument("--rules", type=Path, help="real: divisions and final places, by team id")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    runs_dir: Path = args.runs_dir
    runs_dir.mkdir(parents=True, exist_ok=True)

    if args.stage == "project":
        work = [(s, {"half": dict(REFERENCE_RULES)}, runs_dir / f"proj-{s}.pkl")
                for s in (*TUNE, *HELD)]  # fmt: skip
        with Pool(args.jobs) as pool:
            for message in pool.imap_unordered(project_season, work):
                print(message, flush=True)
    elif args.stage == "tune":
        frame = replay("tune", runs_dir, 0.0, args.jobs)
        sd = chosen_sd(frame)
        (runs_dir / "sd.json").write_text(json.dumps(sd))
        print("chosen", sd)
    else:
        sd = float(json.loads((runs_dir / "sd.json").read_text()))
        if args.stage == "check":
            replay("check", runs_dir, sd, args.jobs)
        elif args.stage == "real":
            replay_real(runs_dir, args.rules, sd)
        else:
            tune, check, real = (pd.read_pickle(runs_dir / f"{n}.pkl")
                                 for n in ("tune", "check", "real"))  # fmt: skip
            text = render(tune, check, real, sd)
            print(text)
            if args.report:
                args.report.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
