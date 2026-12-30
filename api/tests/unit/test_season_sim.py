"""The season simulation (P5, playoff odds), on cases that can be worked out by hand.

Scores are fixed here: a calibration with no spread makes every player score his projection.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pytest

from app.adapters.base import SeasonRules
from app.model.distribution import Calibration, PositionFit
from app.model.season_sim import (
    InjuryRate,
    PlayoffGame,
    Playoffs,
    SimPlayer,
    SimTeam,
    SimulationRefused,
    TeamOdds,
    availability,
    pick_lineups,
    real_results,
    simulate_season,
)
from app.model.value import best_lineup

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
WEEKS = range(1, 19)


def calibration(a: float = 1.0, z: float = 0.0) -> Calibration:
    fit = PositionFit(a=a, b=0.0, z10=-z, z50=0.0, z90=z, floor=0.0, n=1000)
    return Calibration("test", "test", dict.fromkeys(POSITIONS, fit))


FIXED = calibration()
NOISY = calibration(a=10.0, z=1.2816)


def player(pid: int, points: float | Mapping[int, float], position: str = "QB") -> SimPlayer:
    weekly = points if isinstance(points, Mapping) else dict.fromkeys(WEEKS, float(points))
    return SimPlayer(pid, position, weekly)


def team(tid: int, points: float | Mapping[int, float] = 10.0, **record: Any) -> SimTeam:
    """A one-player team (one QB slot), so its score is that player's projection."""
    return SimTeam(tid, [player(tid * 100, points)], **record)


def rules(**over: Any) -> SeasonRules:
    return SeasonRules(**{"playoff_week_start": 3, "playoff_teams": 2} | over)


def round_robin(weeks: Sequence[int]) -> list[tuple[int, int, int | None]]:
    """Four teams: 1v2 3v4, then 1v3 2v4, then 1v4 2v3."""
    pairs = [((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3))]
    return [(w, h, a) for i, w in enumerate(weeks) for h, a in pairs[i % 3]]


def run(teams: list[SimTeam], **over: Any) -> Any:
    args: dict[str, Any] = {
        "schedule": round_robin([1, 2]),
        "slots": ["QB", "BN"],
        "rules": rules(),
        "current_week": 1,
        "calibration": FIXED,
        "runs": 200,
    }
    args |= over
    return simulate_season(teams, **args)


# --------------------------------------------------------------------------- standings
def test_a_clinched_team_is_certain_and_an_eliminated_one_has_no_chance() -> None:
    teams = [team(1, wins=10), team(2, wins=5), team(3, wins=5), team(4, wins=0, losses=10)]
    odds = run(teams, calibration=NOISY)
    assert odds[1].playoffs == 1.0
    assert odds[4].playoffs == 0.0
    assert odds[4].title == 0.0


def test_the_odds_add_up_to_the_places_there_are() -> None:
    teams = [team(t, 100.0 + t) for t in (1, 2, 3, 4, 5, 6)]
    schedule = [(w, h, a) for w in (1, 2) for h, a in ((1, 2), (3, 4), (5, 6))]
    odds = run(teams, schedule=schedule, rules=rules(playoff_teams=3), calibration=NOISY)
    assert sum(o.playoffs for o in odds.values()) == pytest.approx(3.0)
    assert sum(o.title for o in odds.values()) == pytest.approx(1.0)
    assert sum(o.bye for o in odds.values()) == pytest.approx(1.0)  # 3 teams: the top seed sits
    assert sum(o.expected_wins for o in odds.values()) == pytest.approx(6.0)
    for o in odds.values():
        assert sum(o.seeds) == pytest.approx(1.0)


@pytest.mark.parametrize(("points", "expected"), [((900.0, 800.0), 1), ((800.0, 900.0), 2)])
def test_level_on_wins_the_points_scored_decide(points: tuple[float, float], expected: int) -> None:
    teams = [
        team(1, wins=2, points_for=points[0]),
        team(2, wins=2, points_for=points[1]),
        team(3, wins=3),
        team(4),
    ]
    odds = run(teams, current_week=3, schedule=[])
    assert odds[expected].playoffs == 1.0
    assert odds[3 - expected].playoffs == 0.0


def test_level_on_wins_head_to_head_can_decide_before_points() -> None:
    teams = [
        team(1, wins=2, points_for=800.0),
        team(2, wins=2, points_for=900.0),
        team(3, wins=3),
        team(4),
    ]
    odds = run(
        teams,
        current_week=3,
        schedule=[],
        rules=rules(tiebreaker="head_to_head"),
        played=[(1, 2, 1.0), (3, 4, 1.0)],
    )
    assert (odds[1].playoffs, odds[2].playoffs) == (1.0, 0.0)


def test_each_division_leader_is_seeded_first() -> None:
    teams = [
        team(1, wins=9, division=0),
        team(2, wins=8, division=0),
        team(3, wins=2, division=1),
        team(4, wins=1, division=1),
    ]
    odds = run(teams, current_week=3, schedule=[], rules=rules(divisions=2))
    assert [odds[t].playoffs for t in (1, 2, 3, 4)] == [1.0, 0.0, 1.0, 0.0]
    assert odds[3].seeds[1] == 1.0


def test_the_median_game_gives_the_top_half_a_second_win() -> None:
    teams = [team(t, p) for t, p in ((1, 40.0), (2, 30.0), (3, 20.0), (4, 10.0))]
    odds = run(
        teams, schedule=round_robin([1]), rules=rules(playoff_week_start=2, median_game=True)
    )
    assert [odds[t].expected_wins for t in (1, 2, 3, 4)] == [2.0, 1.0, 1.0, 0.0]


def test_the_odds_after_each_game_average_back_to_the_odds() -> None:
    teams = [team(t, 100.0) for t in (1, 2, 3, 4)]
    odds = run(teams, calibration=NOISY, runs=4000)
    games = odds[1].games
    assert [(g.week, g.opponent) for g in games] == [(1, 2), (2, 3)]
    g = games[0]
    assert g.odds_if_win is not None and g.odds_if_loss is not None
    assert g.odds_if_win > odds[1].playoffs > g.odds_if_loss
    assert g.win * g.odds_if_win + (1 - g.win) * g.odds_if_loss == pytest.approx(odds[1].playoffs)


# --------------------------------------------------------------------------- lineups in a season
def test_the_backup_starts_on_a_bye_and_while_the_starter_is_out() -> None:
    hurt = SimTeam(1, [player(100, {1: 0.0, 2: 0.0}), player(101, 15.0)])
    others = [team(2, 14.0), team(3, 16.0), team(4, 1.0)]
    odds = run([hurt, *others], schedule=round_robin([1, 2]))
    assert [g.win for g in odds[1].games] == [1.0, 0.0]  # beats 14, loses to 16


def test_a_bye_in_an_odd_sized_league_is_not_a_game() -> None:
    teams = [team(t, 10.0 * t) for t in (1, 2, 3)]
    schedule = [(1, 1, 2), (1, 3, None), (2, 1, 3), (2, 2, None)]
    odds = run(teams, schedule=schedule)
    assert [(g.week, g.opponent) for g in odds[3].games] == [(2, 1)]
    assert [odds[t].expected_wins for t in (1, 2, 3)] == [0.0, 1.0, 1.0]


# --------------------------------------------------------------------------- the bracket
def test_a_two_week_final_adds_both_weeks() -> None:
    # one team is far ahead in week 3 and behind in week 4
    teams = [team(1, {3: 100.0, 4: 0.0}, wins=3), team(2, 60.0, wins=3), team(3), team(4)]
    one = run(teams, current_week=3, schedule=[])
    two = run(teams, current_week=3, schedule=[], rules=rules(playoff_round="two_week_final"))
    assert (one[1].title, two[1].title) == (1.0, 0.0)


@pytest.mark.parametrize(("reseed", "champion"), [(False, 4), (True, 2)])
def test_reseeding_changes_who_meets_whom(reseed: bool, champion: int) -> None:
    # Weeks 3, 4 and 5 are the three rounds of a six-team bracket.
    scores = {
        1: {3: 0.0, 4: 50.0, 5: 1.0},
        2: {3: 0.0, 4: 100.0, 5: 100.0},
        3: {3: 1.0, 4: 1.0, 5: 1.0},
        4: {3: 90.0, 4: 80.0, 5: 200.0},
        5: {3: 2.0, 4: 2.0, 5: 2.0},
        6: {3: 90.0, 4: 60.0, 5: 10.0},
    }
    teams = [team(t, scores[t], wins=10 - t) for t in scores]
    odds = run(
        teams, current_week=3, schedule=[], rules=rules(playoff_teams=6, playoff_reseed=reseed)
    )
    assert odds[champion].title == 1.0
    assert [odds[t].bye for t in (1, 2, 3)] == [1.0, 1.0, 0.0]


# --------------------------------------------------------------------------- injuries
def draws(runs: int, weeks: int, value: float) -> np.ndarray:
    return np.full((runs, weeks), value)


def test_an_injury_lasts_its_length_in_games_and_a_bye_is_not_one() -> None:
    rate = InjuryRate(onset=0.5, lengths=(0.0, 1.0), never_back=0.0)
    points = np.array([10.0, 10.0, 0.0, 10.0, 10.0])  # week 3 is a bye
    onset = draws(1, 5, 0.9)
    onset[0, 1] = 0.1  # hurt in week 2: out that game and the next one
    mask = availability(points, np.ones(5), rate, draws(1, 5, 0.5), onset, draws(1, 5, 0.5))
    assert mask.tolist() == [[True, False, False, False, True]]


def test_a_player_already_out_is_not_hurt_again_for_the_same_weeks() -> None:
    rate = InjuryRate(onset=1.0, lengths=(0.0, 0.0, 1.0), never_back=0.0)
    points = np.array([0.0, 0.0, 10.0])
    onset = draws(1, 3, 0.0)
    onset[0, 2] = 1.0  # nothing new the week he is back
    mask = availability(points, np.ones(3), rate, draws(1, 3, 0.5), onset, draws(1, 3, 0.5))
    assert mask.tolist() == [[False, False, True]]


def test_a_doubtful_player_plays_only_as_often_as_his_chance() -> None:
    u = np.array([[0.1, 0.1], [0.9, 0.1]])
    mask = availability(np.array([10.0, 10.0]), np.array([0.5, 1.0]), None, u, u, u)
    assert mask.tolist() == [[True, True], [False, True]]


def test_future_injuries_cost_a_thin_team_more_than_a_deep_one() -> None:
    thin = SimTeam(1, [player(100, 20.0)])
    deep = SimTeam(2, [player(200, 20.0), player(201, 19.0)])
    others = [team(3, 15.0), team(4, 15.0)]
    teams = [thin, deep, *others]
    injuries = {"QB": InjuryRate(onset=0.3, lengths=(0.0, 1.0), never_back=0.1)}
    hurt = run(teams, injuries=injuries, runs=4000)
    assert hurt[1].expected_wins < hurt[2].expected_wins


# --------------------------------------------------------------------------- repeatability
def test_the_same_seed_gives_the_same_answer_whatever_the_order() -> None:
    teams = [team(t, 100.0 + t) for t in (1, 2, 3, 4)]
    injuries = {"QB": InjuryRate(onset=0.05, lengths=(0.5, 0.5), never_back=0.1)}
    a = run(teams, calibration=NOISY, injuries=injuries, seed=7, strength_sd=0.1)
    b = run(teams[::-1], calibration=NOISY, injuries=injuries, seed=7, strength_sd=0.1)
    c = run(teams, calibration=NOISY, injuries=injuries, seed=8, strength_sd=0.1)
    assert a == b
    assert a != c


def test_uncertainty_about_team_strength_pulls_a_favourite_toward_the_rest() -> None:
    teams = [team(1, 130.0), team(2, 100.0), team(3, 100.0), team(4, 100.0)]
    sure = run(teams, calibration=NOISY, runs=4000)
    unsure = run(teams, calibration=NOISY, runs=4000, strength_sd=0.3)
    assert unsure[1].playoffs < sure[1].playoffs


# --------------------------------------------------------------------------- refusals
@pytest.mark.parametrize(
    ("over", "reason"),
    [
        ({"schedule": [(1, 1, 2), (1, 3, 9), (2, 1, 3), (2, 2, 4)]}, "schedule"),
        ({"schedule": round_robin([1])}, "schedule"),
        ({"schedule": [*round_robin([1, 2]), (2, 1, 2)]}, "schedule"),
        ({"rules": rules(unsupported="playoff tiebreaker")}, "playoff tiebreaker"),
        ({"rules": rules(playoff_week_start=None)}, "playoffs"),
        ({"rules": rules(playoff_teams=5)}, "playoffs"),
        ({"current_week": 4, "schedule": []}, "under way"),
    ],
)
def test_it_refuses_rather_than_guess(over: dict[str, Any], reason: str) -> None:
    with pytest.raises(SimulationRefused, match=reason):
        run([team(t) for t in (1, 2, 3, 4)], **over)


# --------------------------------------------------------------------------- the lineup picker
SLOT_MIXES = (
    ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN"],
    ["QB", "RB", "WR", "FLEX", "FLEX", "SUPER_FLEX", "DEF"],
    ["RB", "WR", "REC_FLEX", "WRRB_FLEX"],  # overlap without nesting
    ["QB", "WRRB_FLEX", "REC_FLEX", "FLEX", "SUPER_FLEX"],
)


@pytest.mark.parametrize("slots", SLOT_MIXES)
def test_the_fast_picker_matches_the_exact_one(slots: list[str]) -> None:
    rng = np.random.default_rng(1)
    for _ in range(60):
        n = int(rng.integers(3, 15))
        positions = [str(p) for p in rng.choice(POSITIONS, n)]
        points = np.round(rng.uniform(-2, 25, n), 1)
        available = rng.random((40, n)) < 0.7
        started = pick_lineups(slots, positions, points, available)
        assert not (started & ~available).any()
        starting = [s for s in slots if s != "BN"]
        for mask, chosen in zip(available, started, strict=True):
            pairs = [
                (p, float(v) if m else 0.0) for p, v, m in zip(positions, points, mask, strict=True)
            ]
            best, _ = best_lineup(starting, pairs)
            assert points[chosen].sum() == pytest.approx(best)


# --------------------------------------------------------------------------- playoffs under way
def seeded(points: Sequence[float]) -> list[SimTeam]:
    """Team 1 finished first, team 2 second and so on; `points` is what each scores a week."""
    return [team(i + 1, p, wins=9 - i, losses=i) for i, p in enumerate(points)]


def playoffs(
    teams: list[SimTeam], games: Sequence[PlayoffGame], week: int, **over: Any
) -> dict[int, TeamOdds]:
    args: dict[str, Any] = {
        "schedule": [],
        "rules": rules(playoff_teams=4),
        "current_week": week,
        "playoffs": Playoffs(tuple(games)),
    }
    odds: dict[int, TeamOdds] = run(teams, **args | over)
    return odds


FIRST_ROUND = [PlayoffGame(1, 1, 4, 4), PlayoffGame(1, 2, 3, 2)]


def test_a_beaten_team_is_out_and_the_title_comes_from_who_is_left() -> None:
    teams = seeded([99, 20, 10, 10, 10])
    banked = {t.team_id: {3: 0.0} for t in teams}

    odds = playoffs(teams, FIRST_ROUND, 4, banked=banked)

    assert (odds[1].result, odds[1].out_round, odds[1].title) == ("knocked", 1, 0.0)
    assert (odds[3].result, odds[3].title) == ("knocked", 0.0)
    assert (odds[5].result, odds[5].playoffs, odds[5].title) == ("missed", 0.0, 0.0)
    assert (odds[2].result, odds[2].playoffs, odds[2].title) == (None, 1.0, 1.0)
    assert (odds[4].result, odds[4].title) == (None, 0.0)


def test_a_finished_round_the_platform_has_not_marked_is_decided_by_its_scores() -> None:
    teams = seeded([10, 10, 10, 10])
    banked = {1: {3: 50.0}, 2: {3: 40.0}, 3: {3: 90.0}, 4: {3: 80.0}}
    games = [PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, None)]

    odds = playoffs(teams, games, 4, banked=banked)

    assert [odds[i].result for i in (1, 2, 3, 4)] == ["knocked", "knocked", None, None]


def test_it_will_not_guess_a_finished_round_without_its_scores() -> None:
    with pytest.raises(SimulationRefused, match="results"):
        playoffs(seeded([10] * 4), [PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, 2)], 4)


def test_nobody_is_out_while_the_first_round_is_still_being_played() -> None:
    games = [PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, None)]
    odds = playoffs(seeded([30, 20, 10, 10, 5]), games, 3)
    assert [odds[i].result for i in range(1, 6)] == [None, None, None, None, "missed"]
    assert odds[1].title == 1.0


def test_the_first_week_of_a_two_week_round_counts() -> None:
    teams = seeded([60, 10])
    odds = playoffs(
        teams,
        [PlayoffGame(1, 1, 2, None)],
        4,
        rules=rules(playoff_teams=2, playoff_round="two_week_rounds"),
        banked={1: {3: 0.0}, 2: {3: 100.0}},
    )
    assert (odds[2].title, odds[1].result) == (1.0, None)


def test_the_platforms_seeds_count_over_the_standings() -> None:
    odds = playoffs(
        seeded([10, 10, 10, 10, 10]),
        [],
        3,
        playoffs=Playoffs((), {5: 1, 1: 2, 2: 3, 3: 4, 4: 5}),
    )
    assert (odds[5].result, odds[4].result) == (None, "missed")


def test_a_bye_is_not_a_game_to_match() -> None:
    games = [PlayoffGame(1, 1, None, None), PlayoffGame(1, 2, 3, 3)]
    odds = playoffs(
        seeded([30, 20, 25]),
        games,
        4,
        rules=rules(playoff_teams=3),
        banked={2: {3: 20.0}, 3: {3: 25.0}},
    )
    assert (odds[1].title, odds[2].result, odds[3].result) == (1.0, "knocked", None)


def test_a_bracket_that_does_not_fit_is_refused() -> None:
    games = [PlayoffGame(1, 1, 2, 1), PlayoffGame(1, 3, 4, 3)]
    with pytest.raises(SimulationRefused, match="bracket"):
        playoffs(seeded([10] * 4), games, 4, banked={i: {3: 1.0} for i in (1, 2, 3, 4)})


def test_nobody_is_called_out_during_the_regular_season() -> None:
    teams = [team(1, wins=10), team(2, wins=5), team(3, wins=5), team(4, wins=0, losses=10)]
    assert {o.result for o in run(teams).values()} == {None}


# --------------------------------------------------------------------------- champion and results
SEMIS_DONE = [PlayoffGame(1, 1, 4, 1), PlayoffGame(1, 2, 3, 2)]


def test_the_platforms_winner_of_the_final_is_the_champion() -> None:
    odds = playoffs(seeded([10] * 4), [*SEMIS_DONE, PlayoffGame(2, 1, 2, 2)], 4)
    assert [odds[i].result for i in (1, 2, 3, 4)] == ["knocked", "champion", "knocked", "knocked"]
    assert (odds[2].title, odds[2].out_round) == (1.0, None)
    assert odds[1].out_round == 2


def test_final_scores_crown_a_champion_the_platform_has_not_marked() -> None:
    banked = {1: {3: 1.0, 4: 90.0}, 2: {3: 1.0, 4: 80.0}, 3: {3: 0.0}, 4: {3: 0.0}}
    games = [*SEMIS_DONE, PlayoffGame(2, 1, 2, None)]
    odds = playoffs(seeded([10] * 4), games, 5, banked=banked)
    assert (odds[1].result, odds[2].result) == ("champion", "knocked")


def test_a_final_still_being_played_has_no_champion_however_lopsided() -> None:
    games = [*SEMIS_DONE, PlayoffGame(2, 1, 2, None)]
    odds = playoffs(seeded([99, 1, 1, 1]), games, 4)
    assert (odds[1].title, odds[1].result) == (1.0, None)


def test_the_first_week_of_a_two_week_round_needs_its_scores() -> None:
    with pytest.raises(SimulationRefused, match="results"):
        playoffs(
            seeded([60, 10]),
            [PlayoffGame(1, 1, 2, None)],
            4,
            rules=rules(playoff_teams=2, playoff_round="two_week_rounds"),
            banked={1: {3: 50.0}},
        )


@pytest.mark.parametrize("games", [[], [PlayoffGame(1, 1, 4, 1)]])
def test_a_finished_round_with_games_missing_is_refused(games: list[PlayoffGame]) -> None:
    with pytest.raises(SimulationRefused, match="results"):
        playoffs(seeded([10] * 4), games, 4)


def test_a_bye_team_the_standings_left_out_does_not_fit() -> None:
    games = [PlayoffGame(1, 4, None, None), PlayoffGame(1, 2, 3, None)]
    with pytest.raises(SimulationRefused, match="bracket"):
        playoffs(seeded([10] * 4), games, 3, rules=rules(playoff_teams=3))


def test_results_stand_on_their_own_when_the_bracket_does_not_fit_our_seeding() -> None:
    # 1 v 2 and 3 v 4 is not how we would pair them; who lost is still plain
    games = (PlayoffGame(1, 1, 2, 2), PlayoffGame(1, 3, 4, 3), PlayoffGame(2, 2, 3, 3))
    found = real_results(Playoffs(games), rules(playoff_teams=4), [1, 2, 3, 4, 5], 4, {})
    assert found == {
        1: ("knocked", 1),
        2: ("knocked", 2),
        3: ("champion", None),
        4: ("knocked", 1),
        5: ("missed", None),
    }


def test_scores_alone_crown_no_one_under_rules_we_do_not_support() -> None:
    games = (PlayoffGame(1, 1, 2, None),)
    scores = {1: {3: 90.0}, 2: {3: 10.0}}
    found = real_results(
        Playoffs(games), rules(playoff_teams=2, unsupported="home team bonus"), [1, 2], 4, scores
    )
    assert found == {}


def test_there_are_no_results_before_the_playoffs() -> None:
    games = (PlayoffGame(1, 1, 2, 2),)
    assert real_results(Playoffs(games), rules(), [1, 2, 3], 2, {}) == {}


# --------------------------------------------------------------------------- second review
def test_a_team_a_game_names_is_never_marked_missed() -> None:
    # the commissioner put seed 5 in seed 4's place; the platform's seeds still say 1-4
    games = (PlayoffGame(1, 1, 5, None), PlayoffGame(1, 2, 3, None))
    seeds = {t: t for t in range(1, 7)}
    found = real_results(Playoffs(games, seeds), rules(playoff_teams=4), list(seeds), 3, {})
    assert 5 not in found
    assert found[6] == ("missed", None)


def test_a_later_round_says_who_won_an_unmarked_tie() -> None:
    games = (PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, 2), PlayoffGame(2, 4, 2, None))
    banked = {t: {3: 50.0} for t in (1, 2, 3, 4)}
    found = real_results(Playoffs(games), rules(playoff_teams=4), [1, 2, 3, 4], 4, banked)
    assert found == {1: ("knocked", 1), 3: ("knocked", 1)}

    odds = playoffs(seeded([10, 10, 10, 30]), games, 4, banked=banked)
    assert (odds[1].result, odds[1].title) == ("knocked", 0.0)
    assert odds[4].title > 0


@pytest.mark.parametrize(
    ("games", "week"),
    [
        ([*SEMIS_DONE, PlayoffGame(2, 1, 2, None)], 5),  # a level final
        ([PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, 2)], 4),  # a level semi-final
    ],
)
def test_an_unmarked_tie_is_never_decided_by_us(games: list[PlayoffGame], week: int) -> None:
    banked = {t: {3: 50.0, 4: 50.0} for t in (1, 2, 3, 4)}
    with pytest.raises(SimulationRefused, match="results"):
        playoffs(seeded([10] * 4), games, week, banked=banked)


# --------------------------------------------------------------------------- M-52
# the platform can list a later round before the earlier one is over
EARLY = [PlayoffGame(1, 1, 4, None), PlayoffGame(1, 2, 3, None), PlayoffGame(2, 1, None, None)]


@pytest.mark.parametrize(
    ("length", "week"),
    [("one_week", 3), ("two_week_rounds", 4)],  # the second: one of its two weeks still to play
)
def test_a_later_listing_beats_no_one_while_the_round_is_on(length: str, week: int) -> None:
    banked = {t: {3: 50.0 + t} for t in (1, 2, 3, 4)} if week > 3 else {}
    league = rules(playoff_teams=4, playoff_round=length)
    assert real_results(Playoffs(tuple(EARLY)), league, [1, 2, 3, 4], week, banked) == {}

    odds = playoffs(seeded([10, 10, 10, 30]), EARLY, week, rules=league, banked=banked)
    assert (odds[4].result, odds[4].title > 0) == (None, True)


def test_a_bye_team_listed_early_in_the_next_round_beats_no_one() -> None:
    games = (PlayoffGame(1, 1, None, None), PlayoffGame(1, 2, 3, None), PlayoffGame(2, 1, 2, None))
    league = rules(playoff_teams=3)
    assert real_results(Playoffs(games), league, [1, 2, 3], 3, {}) == {}


def test_a_later_listing_counts_once_the_two_weeks_are_over() -> None:
    banked = {t: {3: 50.0, 4: 50.0} for t in (1, 2, 3, 4)}  # level: only the listing tells
    league = rules(playoff_teams=4, playoff_round="two_week_rounds")
    found = real_results(Playoffs(tuple(EARLY)), league, [1, 2, 3, 4], 5, banked)
    assert found == {4: ("knocked", 1)}


# --------------------------------------------------------------------------- M-53
# 4 lost to 1, and the commissioner put him through to the final by hand
PUT_THROUGH = [PlayoffGame(1, 1, 4, 1), PlayoffGame(1, 2, 3, 2), PlayoffGame(2, 4, 2, None)]


def test_a_beaten_team_the_next_round_names_is_not_out() -> None:
    found = real_results(Playoffs(tuple(PUT_THROUGH)), rules(playoff_teams=4), [1, 2, 3, 4], 4, {})
    assert found == {3: ("knocked", 1)}

    # no run of ours can have him in the final: the odds are refused, the results are not
    with pytest.raises(SimulationRefused, match="bracket"):
        playoffs(seeded([10] * 4), PUT_THROUGH, 4)


def test_a_loss_on_points_is_ignored_for_a_team_named_again_two_week_rounds() -> None:
    # 1 outscored 4, and the next round names them both
    games = (
        PlayoffGame(1, 1, 4, None),
        PlayoffGame(1, 2, 3, None),
        PlayoffGame(2, 1, None, None),
        PlayoffGame(2, 4, None, None),
    )
    banked = {1: {3: 90.0, 4: 90.0}, 2: {3: 80.0, 4: 80.0}, 3: {3: 1.0, 4: 1.0}}
    banked[4] = {3: 2.0, 4: 2.0}
    league = rules(playoff_teams=4, playoff_round="two_week_rounds")
    found = real_results(Playoffs(games), league, [1, 2, 3, 4], 5, banked)
    assert found == {3: ("knocked", 1)}


def test_a_beaten_team_named_alone_like_a_bye_is_not_out() -> None:
    games = (PlayoffGame(1, 2, 3, 2), PlayoffGame(2, 3, None, None))
    found = real_results(Playoffs(games), rules(playoff_teams=3), [1, 2, 3], 4, {})
    assert 3 not in found


@pytest.mark.parametrize("order", [1, -1])
def test_a_team_put_through_can_still_win_the_title(order: int) -> None:
    games = [*PUT_THROUGH[:2], PlayoffGame(2, 4, 2, 4)]
    league = rules(playoff_teams=4)
    found = real_results(Playoffs(tuple(games[::order])), league, [1, 2, 3, 4], 5, {})
    assert (found[4], found[2], found[3]) == (("champion", None), ("knocked", 2), ("knocked", 1))


def test_a_properly_beaten_team_is_still_out_and_the_winner_champion() -> None:
    games = (PlayoffGame(1, 1, 4, 1), PlayoffGame(1, 2, 3, 2), PlayoffGame(2, 1, 2, 2))
    found = real_results(Playoffs(games), rules(playoff_teams=4), [1, 2, 3, 4], 5, {})
    assert found == {
        1: ("knocked", 2),
        2: ("champion", None),
        3: ("knocked", 1),
        4: ("knocked", 1),
    }
