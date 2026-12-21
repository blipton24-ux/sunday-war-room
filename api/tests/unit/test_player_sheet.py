"""The player sheet's season, Coming up and usage pieces (ADR-150), as pure functions."""

from app.services.player_sheet import matchup_tiers, season_rank, usage_stats


def test_matchup_tiers_split_defenses_into_thirds_by_points_allowed() -> None:
    # 6 defenses: the 2 that allow the most are easy, the 2 that allow the least are tough.
    allowed = {"CHI": 24.0, "DAL": 22.0, "GB": 18.0, "NYJ": 17.0, "MIN": 12.0, "BAL": 11.0}
    tiers = matchup_tiers(allowed)
    assert tiers == {
        "CHI": "easy", "DAL": "easy", "GB": "fair", "NYJ": "fair", "MIN": "tough", "BAL": "tough"
    }  # fmt: skip


def test_matchup_tiers_with_32_teams_give_11_11_10() -> None:
    allowed = {f"T{i:02}": float(100 - i) for i in range(32)}
    tiers = list(matchup_tiers(allowed).values())
    assert (tiers.count("easy"), tiers.count("fair"), tiers.count("tough")) == (11, 10, 11)


def test_matchup_tiers_need_enough_teams() -> None:
    # Too early in the season to call a defense easy or tough.
    assert matchup_tiers({"CHI": 20.0, "DAL": 10.0}) == {}


def test_season_rank_counts_players_ahead_of_him() -> None:
    totals = {"a": 200.0, "b": 150.0, "c": 150.0, "d": 90.0}
    assert season_rank(totals, "a") == 1
    assert season_rank(totals, "c") == 2  # a tie shares the better rank
    assert season_rank(totals, "d") == 4
    assert season_rank(totals, "zz") is None


def test_usage_compares_his_last_3_games_with_his_season() -> None:
    # week, snap share, carries, targets, red zone touches
    games = [(1, 0.50, 10, 2, 1), (2, 0.60, 12, 4, 1), (3, 0.70, 16, 3, 2),
             (4, 0.70, 18, 5, 3), (5, 0.80, 20, 4, 4)]  # fmt: skip
    u = {s.key: s for s in usage_stats(games)}
    assert set(u) == {"snaps", "carries", "targets", "red_zone"}
    assert u["snaps"].recent == 0.733 and u["snaps"].season == 0.66
    assert u["carries"].recent == 18.0 and u["carries"].season == 15.2
    assert u["red_zone"].recent == 3.0 and u["red_zone"].season == 2.2


def test_usage_leaves_out_a_stat_he_never_has_and_needs_games() -> None:
    # A kicker: no snaps share recorded, no carries or targets.
    assert usage_stats([(1, None, 0, 0, 0), (2, None, 0, 0, 0)]) == []
    assert usage_stats([]) == []
