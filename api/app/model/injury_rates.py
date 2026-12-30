"""How often a regular is lost to injury, and for how long (P5 playoff odds, ADR-174). Pure.

Measured on past seasons from offensive snap counts and injury reports:

* **regular**: once he has taken at least REGULAR of his team's offensive snaps in two straight
  games, he counts for the rest of that season: every game he could play after that is one he
  could be lost in, the ones right after coming back included, as in the simulation;
* **hurt**: he then takes no snap and is on the injury report or a reserve list that week. A
  miss with neither is a benching or a suspension and is left out altogether;
* **length**: team games until his next snap. An absence still running when the season ends is
  only known to be at least that long, so lengths are estimated as survival times
  (Kaplan-Meier), and what never ends is `never_back`.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path

import pandas as pd

from app.model.season_sim import InjuryRate

VERSION = "1.0.0"
POSITIONS = ("QB", "RB", "WR", "TE")
REGULAR = 0.5  # share of offensive snaps
LONGEST = 16  # games: an absence longer than this is the rest of any fantasy season


def rates_file(version: str = VERSION) -> Path:
    return Path(__file__).with_name(f"injury-rates-{version}.json")


def measure_injury_rates(
    snaps: pd.DataFrame, injuries: pd.DataFrame, games: pd.DataFrame
) -> dict[str, InjuryRate]:
    """`snaps`: gsis_id, season, week, position, team, snap (share, one row per game played);
    `injuries`: gsis_id, season, week, report_status, roster_status; `games`: season, week,
    home, away."""
    team_weeks: dict[tuple[int, str], list[int]] = defaultdict(list)
    for g in games.sort_values("week").to_dict("records"):
        for club in (g["home"], g["away"]):
            team_weeks[(int(g["season"]), str(club))].append(int(g["week"]))
    flagged = injuries[injuries["report_status"].notna() | (injuries["roster_status"] == "RES")]
    listed = set(zip(flagged["gsis_id"], flagged["season"], flagged["week"], strict=True))

    at_risk: dict[str, int] = defaultdict(int)
    hurt: dict[str, int] = defaultdict(int)
    absences: dict[str, list[tuple[int, bool]]] = defaultdict(list)  # (games missed, came back)
    rows = snaps[snaps["position"].isin(POSITIONS) & (snaps["snap"] > 0)]
    for _, mine in rows.groupby(["gsis_id", "season"]):
        player, season = str(mine["gsis_id"].iloc[0]), int(mine["season"].iloc[0])
        share = dict(zip(mine["week"], mine["snap"], strict=True))
        team = dict(zip(mine["week"], mine["team"], strict=True))
        position = str(mine["position"].iloc[-1])
        first = int(mine["week"].min())
        club = team[first]
        weeks = team_weeks.get((season, club), [])
        streak, missing, regular = 0, 0, False
        for week in (w for w in weeks if w >= first):
            if week in share:
                if missing:
                    absences[position].append((missing, True))
                    missing = 0
                at_risk[position] += regular
                streak = streak + 1 if share[week] >= REGULAR else 0
                regular = regular or streak >= 2
            elif missing:
                missing += 1
            else:
                if regular and (player, season, week) in listed:
                    at_risk[position] += 1
                    hurt[position] += 1
                    missing = 1
                streak = 0
        if missing:
            absences[position].append((missing, False))

    return {
        position: InjuryRate(hurt[position] / at_risk[position], *_lengths(absences[position]))
        for position in POSITIONS
        if at_risk[position]
    }


def _lengths(absences: list[tuple[int, bool]]) -> tuple[tuple[float, ...], float]:
    """(chance of 1, 2, ... games, chance he is not back) from (games missed, came back)."""
    still = 1.0
    lengths = []
    for games in range(1, LONGEST + 1):
        # still out after `games - 1`: longer absences, and unfinished ones seen that far
        risk = sum(1 for missed, _ in absences if missed >= games)
        back = sum(1 for missed, came_back in absences if came_back and missed == games)
        share = still * back / risk if risk else 0.0
        lengths.append(share)
        still -= share
    while lengths and not lengths[-1]:
        lengths.pop()
    return tuple(lengths), still


def rates_json(rates: Mapping[str, InjuryRate], fitted_on: str) -> str:
    return json.dumps(
        {
            "version": VERSION,
            "fitted_on": fitted_on,
            "positions": {
                position: {
                    "onset": round(rate.onset, 4),
                    "lengths": [round(x, 4) for x in rate.lengths],
                    "never_back": round(rate.never_back, 4),
                }
                for position, rate in sorted(rates.items())
            },
        },
        indent=2,
    )


def load_injury_rates(version: str = VERSION) -> dict[str, InjuryRate]:
    """The committed rates; fails loudly if the file is missing or for another version."""
    raw = json.loads(rates_file(version).read_text(encoding="utf-8"))
    if raw["version"] != version:
        raise RuntimeError(f"{rates_file(version).name} is version {raw['version']}")
    return {
        position: InjuryRate(r["onset"], tuple(r["lengths"]), r["never_back"])
        for position, r in raw["positions"].items()
    }
