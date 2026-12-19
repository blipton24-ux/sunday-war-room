"""Optimal lineup + swap suggestions (Projection Model: Lineup and matchup). Pure.

Fills the league's starting slots to maximize projected points, respecting eligibility.
Players whose game has started are *locked*: they stay where they are and can't be moved in
or out (you can't change them in Sleeper either).

Method: an exact assignment (Hungarian algorithm) of players to open slots, maximizing total
projected points. Exact for any slot mix, including overlapping flex types such as
REC_FLEX + WRRB_FLEX where "fill restrictive slots first" can be wrong.

Players who may not play (model 2.0.0; owner's rules 2026-12-01, ADR-082):
* who starts: ranked by the "if he plays" number, but a player under CHANCE_LINE to play is
  ranked by his chance-weighted value (benched by default, with a note);
* which slot: among equal-point arrangements, players who may not play and late kickoffs go to
  flex slots, so a late scratch can be replaced by more positions (a tie-break, never points);
* jam check: if no bench player eligible for his slot will still be unlocked when his status is
  due (90 minutes before his kickoff), the choice is made now on his chance-weighted value.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

ELIGIBLE: dict[str, frozenset[str]] = {
    "QB": frozenset({"QB"}),
    "RB": frozenset({"RB"}),
    "WR": frozenset({"WR"}),
    "TE": frozenset({"TE"}),
    "K": frozenset({"K"}),
    "DEF": frozenset({"DEF"}),
    "REC_FLEX": frozenset({"WR", "TE"}),
    "WRRB_FLEX": frozenset({"WR", "RB"}),
    "FLEX": frozenset({"RB", "WR", "TE"}),
    "SUPER_FLEX": frozenset({"QB", "RB", "WR", "TE"}),
}


@dataclass(frozen=True)
class LineupPlayer:
    player_id: int
    position: str
    points: float
    current_slot: str  # a starting slot, or BN / IR / TAXI
    locked: bool = False
    p_play: float = 1.0  # the chance he plays (model 2.0.0); 1 when known or not modelled
    expected: float | None = None  # points x p_play
    kickoff_at: datetime | None = None  # his game, while it has not started


@dataclass(frozen=True)
class Swap:
    slot: str
    player_in: int
    player_out: int | None  # None: the slot was empty
    gain: float


@dataclass(frozen=True)
class Move:
    """A starter who stays in the lineup but changes slot (e.g. a Questionable WR to FLEX)."""

    player_id: int
    from_slot: str
    to_slot: str


@dataclass(frozen=True)
class QuestionablePlan:
    """Advice for a player who may not play. `kind`:
    start_if_active: he starts; if he is out, `fallback` can still be swapped in in time;
    decided_start: jammed (no fallback open in time), starts on his chance-weighted value;
    decided_bench: jammed, and `fallback` (who took his place) is the better bet now;
    benched_low_chance: under CHANCE_LINE, benched for `fallback`; start him only if active."""

    player_id: int
    kind: str
    slot: str | None
    p_play: float
    status_due: datetime | None
    fallback: int | None = None


@dataclass
class LineupResult:
    slots: list[tuple[str, int | None]]  # optimal: (slot, player_id) in league slot order
    current_points: float
    optimal_points: float
    swaps: list[Swap] = field(default_factory=list)
    moves: list[Move] = field(default_factory=list)
    plans: list[QuestionablePlan] = field(default_factory=list)


def _eligible(slot: str, p: LineupPlayer) -> bool:
    return p.position in ELIGIBLE.get(slot, frozenset())


def _hungarian_max(weights: np.ndarray) -> list[int]:
    """Assignment maximizing total weight (rows -> distinct columns); needs rows <= cols.

    Classic O(n^3) Kuhn-Munkres with potentials, run on costs = -weights.
    Returns, for each row, the column it gets.
    """
    n_rows, n_cols = weights.shape
    cost = -weights
    u = np.zeros(n_rows + 1)
    v = np.zeros(n_cols + 1)
    match = np.zeros(n_cols + 1, dtype=int)  # match[col] = row (1-based), 0 = free
    way = np.zeros(n_cols + 1, dtype=int)
    for row in range(1, n_rows + 1):
        match[0] = row
        col0 = 0
        minv = np.full(n_cols + 1, np.inf)
        used = np.zeros(n_cols + 1, dtype=bool)
        while True:
            used[col0] = True
            r0 = match[col0]
            delta, col1 = np.inf, 0
            for c in range(1, n_cols + 1):
                if not used[c]:
                    cur = cost[r0 - 1, c - 1] - u[r0] - v[c]
                    if cur < minv[c]:
                        minv[c], way[c] = cur, col0
                    if minv[c] < delta:
                        delta, col1 = minv[c], c
            for c in range(n_cols + 1):
                if used[c]:
                    u[match[c]] += delta
                    v[c] -= delta
                else:
                    minv[c] -= delta
            col0 = col1
            if match[col0] == 0:
                break
        while col0:
            col1 = way[col0]
            match[col0] = match[col1]
            col0 = col1
    result = [0] * n_rows
    for c in range(1, n_cols + 1):
        if match[c]:
            result[match[c] - 1] = c - 1
    return result


INELIGIBLE = -1e6  # an ineligible pairing; never chosen while any eligible option exists


CHANCE_LINE = 0.5  # under this chance to play, ranked by the chance-weighted value
STATUS_LEAD = timedelta(minutes=90)  # inactives are named this long before kickoff
MIN_SWAP_GAIN = 0.5  # points: smaller swaps are noise against a range of about +/-8 (ADR-126)
FLEX_SLOTS = frozenset({"FLEX", "SUPER_FLEX", "REC_FLEX", "WRRB_FLEX"})
FLEX_BONUS = 1e-3  # a tie-break only: far below any real difference in points
CURRENT_BONUS = 1e-6  # keep the current starter when everything else is equal


def fallback_still_open(fallback_kickoff: datetime | None, status_due: datetime) -> bool:
    """Can a bench player whose game kicks off at `fallback_kickoff` still be swapped in when
    the starter's status is due (`status_due`)? A player whose game has started is locked."""
    return fallback_kickoff is not None and fallback_kickoff > status_due


def _value(p: LineupPlayer, decided: set[int]) -> float:
    """What the optimizer ranks him by: the shown number, or the chance-weighted value when he
    is under CHANCE_LINE or jammed (`decided`)."""
    low = p.p_play < CHANCE_LINE or p.player_id in decided
    if p.expected is not None and p.p_play < 1.0 and low:
        return p.expected
    return p.points


def _lateness(players: Sequence[LineupPlayer]) -> dict[int, float]:
    """0 for the earliest kickoff on the roster up to 1 for the latest (0 when unknown)."""
    times = sorted({p.kickoff_at for p in players if p.kickoff_at is not None})
    if len(times) < 2:
        return {p.player_id: 0.0 for p in players}
    rank = {t: i / (len(times) - 1) for i, t in enumerate(times)}
    return {p.player_id: rank[p.kickoff_at] if p.kickoff_at else 0.0 for p in players}


def _assign(
    starting: Sequence[str],
    players: Sequence[LineupPlayer],
    value: dict[int, float],
    late: dict[int, float],
    keep: frozenset[int] = frozenset(),
) -> list[int | None]:
    """`keep`: starters held in their slot like locked ones (a swap too small to suggest)."""
    assigned: list[int | None] = [None] * len(starting)
    fixed = [p for p in players if p.locked or p.player_id in keep]
    # Locked (and kept) starters keep their slot (one per slot, in order).
    for i, slot in enumerate(starting):
        for p in fixed:
            if p.current_slot == slot and p.player_id not in assigned:
                assigned[i] = p.player_id
                break
    open_slots = [i for i, pid in enumerate(assigned) if pid is None]
    pool = [p for p in players if p not in fixed and p.current_slot not in ("IR", "TAXI")]
    if open_slots and pool:
        # Columns: real players, then one "leave empty" column per open slot (weight 0).
        w = np.full((len(open_slots), len(pool) + len(open_slots)), INELIGIBLE)
        w[:, len(pool) :] = 0.0
        for r, i in enumerate(open_slots):
            for c, p in enumerate(pool):
                if _eligible(starting[i], p):
                    weight = value[p.player_id]
                    if p.current_slot == starting[i]:
                        weight += CURRENT_BONUS
                    if starting[i] in FLEX_SLOTS:  # flexibility: may-not-play, late games
                        weight += FLEX_BONUS * (float(p.p_play < 1.0) + late[p.player_id])
                    w[r, c] = weight
        for r, c in enumerate(_hungarian_max(w)):
            if c < len(pool) and w[r, c] > INELIGIBLE / 2:
                assigned[open_slots[r]] = pool[c].player_id
    return assigned


def _maybe(p: LineupPlayer) -> bool:
    """May not play, and his game has not started."""
    return p.p_play < 1.0 and p.kickoff_at is not None and not p.locked


def _due(p: LineupPlayer) -> datetime:
    assert p.kickoff_at is not None
    return p.kickoff_at - STATUS_LEAD


def _bench_for(
    slot: str, assigned: Sequence[int | None], players: Sequence[LineupPlayer]
) -> list[LineupPlayer]:
    starters = set(assigned)
    return [
        p for p in players
        if p.player_id not in starters and not p.locked
        and p.current_slot not in ("IR", "TAXI") and _eligible(slot, p)
    ]  # fmt: skip


def optimal_lineup(roster_slots: Sequence[str], players: Sequence[LineupPlayer]) -> LineupResult:
    starting = [s for s in roster_slots if s in ELIGIBLE]
    by_id = {p.player_id: p for p in players}
    late = _lateness(players)
    decided: set[int] = set()
    values = {p.player_id: _value(p, decided) for p in players}
    assigned = _assign(starting, players, values, late)

    # Jam check: a may-not-play starter with no fallback still open at his status time is
    # decided now, on his chance-weighted value; the lineup is then chosen again.
    for slot, pid in zip(starting, assigned, strict=True):
        p = by_id[pid] if pid is not None else None
        if p is None or not _maybe(p):
            continue
        bench = _bench_for(slot, assigned, players)
        if not any(fallback_still_open(q.kickoff_at, _due(p)) for q in bench):
            decided.add(p.player_id)
    if decided:
        values = {p.player_id: _value(p, decided) for p in players}
        assigned = _assign(starting, players, values, late)

    # ADR-126: a swap under MIN_SWAP_GAIN is noise. Keep its starter where he is and choose the
    # lineup again, so the best lineup, its total and the win chance match the call. A starter
    # worth nothing (out, on bye) or an empty slot is always worth filling.
    keep: frozenset[int] = frozenset()
    while True:
        swaps = suggest_swaps(starting, assigned, players, values)
        small = {s.player_out for s in swaps
                 if s.gain < MIN_SWAP_GAIN and s.player_out is not None
                 and values[s.player_out] > 0}  # fmt: skip
        if not small:
            break
        keep |= small
        assigned = _assign(starting, players, values, late, keep)

    slots = list(zip(starting, assigned, strict=True))
    current_points = sum(values[p.player_id] for p in players if p.current_slot in ELIGIBLE)
    optimal_points = sum(values[pid] for pid in assigned if pid is not None)
    moves = [
        Move(pid, by_id[pid].current_slot, slot)
        for slot, pid in slots
        if pid is not None and by_id[pid].current_slot in ELIGIBLE
        and by_id[pid].current_slot != slot and not by_id[pid].locked
    ]  # fmt: skip
    return LineupResult(
        slots=slots,
        current_points=round(current_points, 2),
        optimal_points=round(optimal_points, 2),
        swaps=swaps,
        moves=moves,
        plans=_plans(starting, assigned, players, decided, late),
    )


def _plans(
    starting: Sequence[str],
    assigned: Sequence[int | None],
    players: Sequence[LineupPlayer],
    decided: set[int],
    late: dict[int, float],
) -> list[QuestionablePlan]:
    """One plan per may-not-play player who starts, or who would start on his "if he plays"
    number but is benched (low chance, or jammed)."""
    by_id = {p.player_id: p for p in players}
    plans = []
    for slot, pid in zip(starting, assigned, strict=True):
        p = by_id[pid] if pid is not None else None
        if p is None or not _maybe(p):
            continue
        if p.player_id in decided:
            plans.append(QuestionablePlan(p.player_id, "decided_start", slot, p.p_play, _due(p)))
            continue
        open_then = [q for q in _bench_for(slot, assigned, players)
                     if fallback_still_open(q.kickoff_at, _due(p))]  # fmt: skip
        best = max(open_then, key=lambda q: q.points, default=None)
        plans.append(QuestionablePlan(p.player_id, "start_if_active", slot, p.p_play, _due(p),
                                      best.player_id if best else None))  # fmt: skip
    # Benched only because of his chance: who would start on the "if he plays" numbers.
    shown = _assign(starting, players, {p.player_id: p.points for p in players}, late)
    starters, shown_set = set(assigned), set(shown)
    # Who came in because of the chance: in the final lineup, not in the "if he plays" one.
    incoming = sorted((by_id[q] for q in starters - shown_set if q is not None),
                      key=lambda q: -q.points)  # fmt: skip
    for pid in shown:
        p = by_id[pid] if pid is not None else None
        if p is None or p.player_id in starters or not _maybe(p):
            continue
        taker = next((q for q in incoming if q.position == p.position), None)
        taker = taker or next(iter(incoming), None)
        if taker is not None:
            incoming.remove(taker)
        kind = "decided_bench" if p.player_id in decided else "benched_low_chance"
        plans.append(QuestionablePlan(p.player_id, kind, None, p.p_play, _due(p),
                                      taker.player_id if taker else None))  # fmt: skip
    return plans


def suggest_swaps(
    starting: Sequence[str],
    optimal: Sequence[int | None],
    players: Sequence[LineupPlayer],
    values: dict[int, float] | None = None,
) -> list[Swap]:
    """Pair each player entering the lineup with the specific starter whose place they take.

    Incoming players (in the optimal lineup, not starting now) are matched to outgoing players
    (starting now, not in the optimal lineup). Each incoming player replaces the lowest-projected
    outgoing player they're eligible to replace, so every swap is a move the user can make.
    """
    by_id = {p.player_id: p for p in players}
    value = values or {p.player_id: p.points for p in players}
    current_starters = {p.player_id for p in players if p.current_slot in ELIGIBLE}
    optimal_set = {pid for pid in optimal if pid is not None}
    incoming = sorted(
        (by_id[pid] for pid in optimal_set - current_starters), key=lambda p: -value[p.player_id]
    )
    outgoing = sorted(
        (by_id[pid] for pid in current_starters - optimal_set), key=lambda p: value[p.player_id]
    )
    empty_slots = [
        s for s in starting
        if sum(1 for p in players if p.current_slot == s) < list(starting).count(s)
    ]  # fmt: skip

    swaps = []
    for p_in in incoming:
        match = next((o for o in outgoing if _eligible(o.current_slot, p_in)), None)
        if match is None:
            match = next(iter(outgoing), None)
        if match is not None:
            outgoing.remove(match)
            gain = round(value[p_in.player_id] - value[match.player_id], 2)
            swaps.append(Swap(match.current_slot, p_in.player_id, match.player_id, gain))
        else:
            slot = next((s for s in empty_slots if _eligible(s, p_in)), "FLEX")
            if slot in empty_slots:
                empty_slots.remove(slot)
            swaps.append(Swap(slot, p_in.player_id, None, round(value[p_in.player_id], 2)))
    return swaps
