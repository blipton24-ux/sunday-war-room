"""Start/sit for players who may not play (P4 step 10e, owner's rules 2026-12-01, ADR-082):
under 50% benched with a note, may-not-play and late players in FLEX, and the jam check."""

from datetime import UTC, datetime, timedelta

from app.model.lineup import LineupPlayer, fallback_still_open, optimal_lineup

SUN_1PM = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)
SUN_NIGHT = datetime(2026, 12, 7, 1, 20, tzinfo=UTC)
MON_NIGHT = datetime(2026, 12, 8, 1, 15, tzinfo=UTC)
SLOTS = ["QB", "WR", "WR", "FLEX", "BN", "BN", "BN"]


def P(pid: int, pos: str, pts: float, slot: str = "BN", kickoff: datetime = SUN_1PM,
      p_play: float = 1.0) -> LineupPlayer:  # fmt: skip
    return LineupPlayer(pid, pos, pts, slot, p_play=p_play,
                        expected=round(pts * p_play, 2) if p_play < 1 else None,
                        kickoff_at=kickoff)  # fmt: skip


def plan_of(res: object, pid: int) -> object:
    return next(p for p in res.plans if p.player_id == pid)  # type: ignore[attr-defined]


def test_a_fallback_is_open_only_if_his_game_has_not_started_by_the_status_time() -> None:
    due = MON_NIGHT - timedelta(minutes=90)  # Monday-night inactives
    assert not fallback_still_open(SUN_1PM, due)  # played Sunday: locked
    assert fallback_still_open(MON_NIGHT, due)  # the same Monday game: still open
    assert not fallback_still_open(None, due)  # no game (bye): cannot help


def test_under_50_percent_is_benched_with_a_note() -> None:
    roster = [P(1, "QB", 20, "QB"), P(2, "WR", 18, "WR", p_play=0.01), P(3, "WR", 12, "WR"),
              P(4, "WR", 11, "FLEX"), P(5, "WR", 10.5)]  # fmt: skip
    res = optimal_lineup(SLOTS, roster)
    starters = {pid for _, pid in res.slots}
    assert 2 not in starters and 5 in starters
    plan = plan_of(res, 2)
    assert (plan.kind, plan.fallback) == ("benched_low_chance", 5)  # type: ignore[attr-defined]


def test_a_questionable_late_receiver_goes_to_flex_and_the_lineup_keeps_its_points() -> None:
    # a Monday-night RB on the bench can still replace a FLEX scratch; a WR slot could not use him
    roster = [P(1, "QB", 20, "QB"), P(2, "WR", 14, "WR", MON_NIGHT, p_play=0.7),
              P(3, "WR", 12, "WR"), P(4, "WR", 11, "FLEX"),
              P(5, "RB", 8, kickoff=MON_NIGHT)]  # fmt: skip
    res = optimal_lineup(SLOTS, roster)
    assert dict((pid, slot) for slot, pid in res.slots)[2] == "FLEX"
    assert res.optimal_points == 20 + 14 + 12 + 11  # arranging never costs points
    assert any(m.player_id == 2 and m.to_slot == "FLEX" for m in res.moves)
    plan = plan_of(res, 2)
    assert (plan.kind, plan.fallback) == ("start_if_active", 5)  # type: ignore[attr-defined]
    assert plan.status_due == MON_NIGHT - timedelta(minutes=90)  # type: ignore[attr-defined]


def test_jammed_monday_night_receiver_is_decided_now_on_his_chance() -> None:
    # every bench option plays Sunday: by the Monday status, nobody is left to swap in
    def roster(bench_pts: float) -> list[LineupPlayer]:
        return [P(1, "QB", 20, "QB"), P(2, "WR", 14, "WR", MON_NIGHT, p_play=0.64),
                P(3, "WR", 12, "WR"), P(4, "WR", 11, "FLEX"), P(5, "WR", bench_pts)]  # fmt: skip

    benched = optimal_lineup(SLOTS, roster(10.5))  # 14 x 64% = 8.96 < 10.5
    assert 2 not in {pid for _, pid in benched.slots}
    assert plan_of(benched, 2).kind == "decided_bench"  # type: ignore[attr-defined]
    started = optimal_lineup(SLOTS, roster(7.0))  # 8.96 > 7.0: still the better bet
    assert 2 in {pid for _, pid in started.slots}
    assert plan_of(started, 2).kind == "decided_start"  # type: ignore[attr-defined]


def test_without_chances_or_kickoffs_nothing_changes() -> None:
    roster = [LineupPlayer(1, "QB", 20, "QB"), LineupPlayer(2, "WR", 14, "WR"),
              LineupPlayer(3, "WR", 12, "WR"), LineupPlayer(4, "WR", 11, "BN")]  # fmt: skip
    res = optimal_lineup(["QB", "WR", "WR", "BN"], roster)
    assert res.plans == [] and res.moves == [] and res.optimal_points == 46
