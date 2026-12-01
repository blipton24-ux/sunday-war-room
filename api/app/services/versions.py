"""Which model version a screen shows (backlog M-01).

A model version bump must not make past weeks vanish. Every projection row carries the version
that made it, and a frozen row is never changed, so a screen picks, per player:

1. the frozen row, from whichever version froze it (the number the player saw at kickoff);
2. else the current version's row;
3. else the newest row of any version.

Rows of a version computed in shadow (ADR-081: model 2.0.0 beside 1.0.0 before the owner ships
it) are never shown, except in the owner's preview: they were never what users saw. Once that
version ships, its rows computed from the ship time on are shown normally, and the weeks before
keep showing what users saw then. Two frozen rows of shown versions: the current version's.

Grading (the Accuracy page) stays per version: projections from different versions are never
averaged together or subtracted (docs/Specs/Projection-Model.md, integrity rules).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from app.db.models import Projection
from app.model.projection import MODEL_VERSION

MIXED = "mixed"
# Versions computed in shadow, and the time each went live (None: not shipped yet). Step 11 sets
# 2.0.0's ship time when the owner ships it (ADR-081).
SHADOW: dict[str, datetime | None] = {"2.0.0": None}


def is_shadow(row: Projection) -> bool:
    """A row users never saw: its version was still in shadow when it was computed."""
    if row.model_version not in SHADOW:
        return False
    live_from = SHADOW[row.model_version]
    return live_from is None or row.computed_at < live_from


def choose_projections(
    rows: Iterable[Projection], current: str = MODEL_VERSION, *, preview: bool = False
) -> dict[int, Projection]:
    """One projection per player: the frozen one, else the current version's, else the newest.
    Shadow rows are skipped unless `preview` (the owner viewing an unshipped version)."""
    best: dict[int, tuple[tuple[bool, bool, float], Projection]] = {}
    for row in rows:
        if is_shadow(row) and not preview:
            continue
        rank = (row.frozen, row.model_version == current, row.computed_at.timestamp())
        held = best.get(row.player_id)
        if held is None or rank > held[0]:
            best[row.player_id] = (rank, row)
    return {pid: row for pid, (_, row) in best.items()}


def shown_version(rows: Iterable[Projection], current: str = MODEL_VERSION) -> str:
    """The version label for a screen: the one version shown, `mixed`, or the current one."""
    versions = {row.model_version for row in rows}
    if not versions:
        return current
    return versions.pop() if len(versions) == 1 else MIXED
