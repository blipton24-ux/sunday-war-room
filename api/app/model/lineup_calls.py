"""Which lineup calls count, and whether the manager made them (ADR-156). Pure.

Two sources, never mixed within a week:
* `saved_calls`: from the history the app kept (`lineup_snapshots`), split into made and skipped;
* `replayed_calls`: for weeks the app was not watching, the calls it would have made on the lineup
  the manager started, with the Lineup screen's own rules (`optimal_lineup`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from app.model.lineup import LineupPlayer, optimal_lineup


class Snapshot(Protocol):
    @property
    def taken_at(self) -> datetime: ...
    @property
    def starters(self) -> list[dict[str, Any]]: ...  # {slot, player_id}
    @property
    def calls(self) -> list[dict[str, Any]]: ...  # {slot, in, out, gain}


@dataclass(frozen=True)
class LineupCall:
    slot: str
    player_in: int
    player_out: int | None  # None: the spot was empty
    made: bool | None = None  # None: a replay, so only swaps the manager did not make


def replayed_calls(
    roster_slots: Sequence[str], players: Sequence[LineupPlayer]
) -> list[LineupCall]:
    swaps = optimal_lineup(roster_slots, players).swaps
    return [LineupCall(s.slot, s.player_in, s.player_out) for s in swaps]


def saved_calls(
    history: Sequence[Snapshot],
    final_starters: Mapping[int, str],
    kickoffs: Mapping[int, datetime],
) -> list[LineupCall]:
    """The calls that counted in one week. `history`: oldest first. `final_starters`: player ->
    slot in the lineup that played. `kickoffs`: each player's game (absent on a bye).

    A call is settled at the first kickoff among its two players, the last moment it could be
    made. It counts if the app still made it in its last look before then (skipped), or if the
    manager had made it by then. A call that went away on its own was taken back.
    """
    seen: dict[tuple[str, int, int | None], int] = {}  # call -> last look before its deadline
    deadlines: dict[tuple[str, int, int | None], datetime] = {}
    for i, snap in enumerate(history):
        for c in snap.calls:
            key = (c["slot"], c["in"], c["out"])
            times = [kickoffs[p] for p in key[1:] if p in kickoffs]
            if times and snap.taken_at < min(times):
                seen[key], deadlines[key] = i, min(times)

    out: list[LineupCall] = []
    used_in: set[int] = set()
    used_out: set[int] = set()
    # Earliest deadline first: a later call can only replace one that could still be made.
    # On the same deadline, the app's newest word goes first.
    for key in sorted(seen, key=lambda k: (deadlines[k], -seen[k])):
        slot, player_in, player_out = key
        last = max(i for i, s in enumerate(history) if s.taken_at < deadlines[key])
        # What was locked in: the first look after the deadline, else the lineup that played.
        after = history[last + 1 :]
        locked_in = _starters(after[0]) if after else dict(final_starters)
        call: LineupCall | None = None
        if player_in in locked_in:
            sat = _who_sat(slot, player_out, _starters(history[seen[key]]), locked_in)
            if sat is not None or player_out is None:
                call = LineupCall(slot, player_in, sat, made=True)
        elif seen[key] == last and (player_out is None or player_out in locked_in):
            call = LineupCall(slot, player_in, player_out, made=False)
        if call is None or call.player_in in used_in or call.player_out in used_out:
            continue
        used_in.add(call.player_in)
        if call.player_out is not None:
            used_out.add(call.player_out)
        out.append(call)
    return out


def _starters(snap: Snapshot) -> dict[int, str]:
    return {s["player_id"]: s["slot"] for s in snap.starters}


def _who_sat(
    slot: str, player_out: int | None, was: Mapping[int, str], now: Mapping[int, str]
) -> int | None:
    """Who really sat for the suggested player: the one the app named if he did, else a starter
    from the same spot, else any starter who dropped out; None when nobody did."""
    if player_out is not None and player_out not in now:
        return player_out
    benched = [p for p in was if p not in now]
    same_spot = [p for p in benched if was[p] == slot]
    if player_out is None:
        return next(iter(same_spot), None)  # the empty spot was filled, unless it no longer was
    return next(iter(same_spot or benched), None)
