"""nflverse -> PostgreSQL (ADR-030): bulk, idempotent loads. Called from worker jobs only.

A season reload replaces that season's rows in one transaction, so readers never see a
half-loaded season and re-running is always safe.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import polars as pl
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    DepthChartWeek,
    InjuryReport,
    NflGame,
    Player,
    PlayerBackground,
    PlayerWeekStats,
    PlayerWeekUsage,
    TeamWeekUsage,
)
from app.logging import get_logger
from app.nfl_teams import canonical_team, defense_key
from app.services.player_ids import normalize_name
from app.sources import nflverse

log = get_logger("ingest")
BATCH = 2000
KEY_COLS = {"gsis_id", "name", "position", "season", "week", "season_type", "team", "opponent"}


@dataclass(frozen=True)
class NflverseFrames:
    """Everything one ingest needs, loaded up front (network + parsing happen here)."""

    schedule: pl.DataFrame
    player_stats: pl.DataFrame
    defense_stats: pl.DataFrame
    snaps: pl.DataFrame
    ids: pl.DataFrame
    injuries: pl.DataFrame | None = None
    depth: pl.DataFrame | None = None
    background: pl.DataFrame | None = None
    usage: tuple[pl.DataFrame, pl.DataFrame] | None = None  # (players, teams), ADR-071
    player_list: pl.DataFrame | None = None  # every player with an NFL id (M-13)


def fetch_frames(seasons: Sequence[int]) -> NflverseFrames:
    """Blocking (downloads). Run in a thread from async code."""
    ids = nflverse.load_id_crosswalk()
    schedule = nflverse.load_schedule(seasons)
    players, teams, defense = nflverse.load_play_usage(seasons)
    everyone = nflverse.download_players()  # one download for background and the player list
    return NflverseFrames(
        schedule=schedule,
        player_stats=nflverse.load_player_stats(seasons),
        # yards allowed etc. from play-by-play ride along in each defense's weekly stats
        defense_stats=nflverse.add_defense_counts(
            nflverse.load_defense_stats(seasons, schedule), defense
        ),
        snaps=nflverse.load_snap_shares(seasons, ids),
        ids=ids,
        injuries=nflverse.load_injury_reports(seasons),
        depth=nflverse.load_depth_tiers(seasons),
        background=nflverse.load_player_background(everyone),
        usage=(players, teams),
        player_list=nflverse.load_player_list(everyone),
    )


async def _bulk_insert(db: AsyncSession, model: Any, rows: list[dict[str, Any]]) -> None:
    for i in range(0, len(rows), BATCH):
        await db.execute(insert(model).values(rows[i : i + BATCH]))


async def upsert_games(db: AsyncSession, schedule: pl.DataFrame) -> int:
    rows = schedule.to_dicts()
    for i in range(0, len(rows), BATCH):
        stmt = insert(NflGame).values(rows[i : i + BATCH])
        ex = stmt.excluded
        await db.execute(
            stmt.on_conflict_do_update(
                index_elements=[NflGame.game_id],
                set_={
                    "kickoff_at": ex.kickoff_at,
                    "home_score": ex.home_score,
                    "away_score": ex.away_score,
                    "home": ex.home,
                    "away": ex.away,
                    "week": ex.week,
                    "spread_line": ex.spread_line,
                    "total_line": ex.total_line,
                    "roof": ex.roof,
                },
            )
        )
    return len(rows)


def stats_rows(frames: NflverseFrames) -> list[dict[str, Any]]:
    """One dict per player-week: key columns + a compact `stats` map (zeros omitted)."""
    snaps = frames.snaps.rename({"offense_pct": "offense_snap_pct"})
    out: list[dict[str, Any]] = []
    for frame in (frames.player_stats, frames.defense_stats):
        joined = frame.join(snaps, on=["gsis_id", "season", "week"], how="left")
        for rec in joined.iter_rows(named=True):
            stats = {
                k: float(v)
                for k, v in rec.items()
                if k not in KEY_COLS and k != "offense_snap_pct" and v
            }
            out.append(
                {
                    "gsis_id": rec["gsis_id"],
                    "season": rec["season"],
                    "week": rec["week"],
                    "season_type": rec["season_type"],
                    "position": rec["position"],
                    "team": rec["team"],
                    "opponent": rec["opponent"],
                    "stats": stats,
                    "offense_snap_pct": rec.get("offense_snap_pct"),
                }
            )
    # One row per key even if upstream ever duplicates one (e.g. a mid-week trade glitch).
    dedup = {(r["gsis_id"], r["season"], r["week"]): r for r in out}
    if len(dedup) != len(out):
        log.warning("duplicate_player_weeks", dropped=len(out) - len(dedup))
    return list(dedup.values())


async def replace_week_stats(db: AsyncSession, rows: list[dict[str, Any]]) -> int:
    seasons = sorted({r["season"] for r in rows})
    await db.execute(delete(PlayerWeekStats).where(PlayerWeekStats.season.in_(seasons)))
    await _bulk_insert(db, PlayerWeekStats, rows)
    return len(rows)


def mark_played(injuries: pl.DataFrame, snaps: pl.DataFrame) -> pl.DataFrame:
    """`injuries` with `played`: an offensive snap that week (ADR-068). Null for a week with no
    snap counts at all yet, so an unplayed week is never read as "sat out"."""
    covered = snaps.select("season", "week").unique().with_columns(pl.lit(True).alias("_covered"))
    took = snaps.filter(pl.col("offense_pct") > 0).select("gsis_id", "season", "week").unique()
    took = took.with_columns(pl.lit(True).alias("_took"))
    return (
        injuries.join(covered, on=["season", "week"], how="left")
        .join(took, on=["gsis_id", "season", "week"], how="left")
        .with_columns(
            pl.when(pl.col("_covered")).then(pl.col("_took").fill_null(False)).alias("played")
        )
        .drop("_covered", "_took")
    )


async def replace_injury_reports(db: AsyncSession, injuries: pl.DataFrame) -> int:
    rows = injuries.to_dicts()
    seasons = sorted({r["season"] for r in rows})
    await db.execute(delete(InjuryReport).where(InjuryReport.season.in_(seasons)))
    await _bulk_insert(db, InjuryReport, rows)
    return len(rows)


async def replace_depth_charts(db: AsyncSession, depth: pl.DataFrame) -> int:
    rows = depth.to_dicts()
    seasons = sorted({r["season"] for r in rows})
    await db.execute(delete(DepthChartWeek).where(DepthChartWeek.season.in_(seasons)))
    await _bulk_insert(db, DepthChartWeek, rows)
    return len(rows)


async def replace_play_usage(
    db: AsyncSession, players: pl.DataFrame, teams: pl.DataFrame, seasons: Sequence[int]
) -> int:
    """Replace the loaded seasons' play-by-play counts (ADR-071). Deletes by the requested
    seasons, so a season whose counts shrink never keeps stale rows."""
    for model in (PlayerWeekUsage, TeamWeekUsage):
        await db.execute(delete(model).where(model.season.in_(list(seasons))))
    await _bulk_insert(db, PlayerWeekUsage, players.to_dicts())
    await _bulk_insert(db, TeamWeekUsage, teams.to_dicts())
    return players.height


async def replace_player_background(db: AsyncSession, background: pl.DataFrame) -> int:
    """Every player at once: the source is one table, not split by season."""
    if background.is_empty():  # never wipe the table because a download came back empty
        log.warning("player_background_empty")
        return 0
    rows = background.to_dicts()
    await db.execute(delete(PlayerBackground))
    await _bulk_insert(db, PlayerBackground, rows)
    return len(rows)


async def apply_crosswalk(db: AsyncSession, ids: pl.DataFrame) -> int:
    """Set players.gsis_id from nflverse's sleeper_id mapping; team defenses get TEAM_<abbr>.

    gsis_id is unique, so an id that moved to a different Sleeper player is first cleared.
    """
    mapping = {
        r["sleeper_id"]: r["gsis_id"]
        for r in ids.filter(pl.col("sleeper_id").is_not_null()).iter_rows(named=True)
    }
    rows = await db.execute(select(Player.id, Player.sleeper_id, Player.position, Player.gsis_id))
    changes: dict[int, str] = {}
    for pid, sid, pos, current in rows:
        if sid is None:
            continue
        target = defense_key(sid) if pos == "DEF" else mapping.get(sid)
        if target is not None and target != current:
            changes[pid] = target
    if not changes:
        return 0
    ids_changing = list(changes)
    # Free every gsis id about to be (re)claimed, including by its current holder, so the
    # unique constraint can't trip mid-update; then write all new links in one batch.
    await db.execute(
        update(Player)
        .where(Player.gsis_id.in_(set(changes.values())) | Player.id.in_(ids_changing))
        .values(gsis_id=None)
    )
    await db.execute(update(Player), [{"id": pid, "gsis_id": g} for pid, g in changes.items()])
    return len(changes)


async def link_from_player_list(db: AsyncSession, everyone: pl.DataFrame) -> int:
    """Link players the crosswalk missed (rookies, backlog M-13) from nflverse's player list.

    By ESPN id first, else by name + position + team when exactly one nflverse player fits; never
    a guess. A gsis id another player already holds is left alone. Fills a missing ESPN id too.
    """
    taken = set((await db.scalars(select(Player.gsis_id).where(Player.gsis_id.is_not(None)))).all())
    free = everyone.filter(~pl.col("gsis_id").is_in(list(taken)))
    by_espn = {r["espn_id"]: r for r in free.iter_rows(named=True) if r["espn_id"]}
    by_name: dict[tuple[str, str | None, str | None], list[dict[str, Any]]] = {}
    for r in free.iter_rows(named=True):
        key = (normalize_name(r["name"] or ""), r["position"], canonical_team(r["team"]))
        by_name.setdefault(key, []).append(r)

    unlinked = await db.scalars(
        select(Player).where(Player.gsis_id.is_(None), Player.position != "DEF")
    )
    claimed: set[str] = set()
    updates: list[dict[str, Any]] = []
    for p in unlinked:
        hit = by_espn.get(p.espn_id) if p.espn_id else None
        if hit is None:
            fits = by_name.get((normalize_name(p.name), p.position, canonical_team(p.nfl_team)), [])
            hit = fits[0] if len(fits) == 1 else None
        if hit is None or hit["gsis_id"] in claimed:
            continue
        claimed.add(hit["gsis_id"])
        row: dict[str, Any] = {"id": p.id, "gsis_id": hit["gsis_id"]}
        if p.espn_id is None and hit["espn_id"]:
            row["espn_id"] = hit["espn_id"]
        updates.append(row)
    for row in updates:  # rows differ in keys, so one statement each (a handful a week)
        await db.execute(update(Player).where(Player.id == row.pop("id")).values(**row))
    if updates:
        log.info("players_linked_from_list", count=len(updates))
    return len(updates)


async def fill_espn_ids(db: AsyncSession, ids: pl.DataFrame) -> int:
    """ESPN ids (used for headshots, ADR-032) where Sleeper didn't provide one."""
    mapping = {
        r["sleeper_id"]: r["espn_id"]
        for r in ids.filter(
            pl.col("sleeper_id").is_not_null() & pl.col("espn_id").is_not_null()
        ).iter_rows(named=True)
    }
    rows = await db.execute(
        select(Player.id, Player.sleeper_id).where(
            Player.espn_id.is_(None), Player.sleeper_id.is_not(None)
        )
    )
    updates = [{"id": pid, "espn_id": mapping[sid]} for pid, sid in rows if sid in mapping]
    if updates:
        await db.execute(update(Player), updates)
    return len(updates)


async def ingest_nflverse(db: AsyncSession, seasons: Sequence[int]) -> dict[str, int]:
    frames = await asyncio.to_thread(fetch_frames, seasons)
    games = await upsert_games(db, frames.schedule)
    stats = await replace_week_stats(db, stats_rows(frames))
    injuries = 0
    if frames.injuries is not None:
        marked = mark_played(frames.injuries, frames.snaps)
        injuries = await replace_injury_reports(db, marked)
    depth = await replace_depth_charts(db, frames.depth) if frames.depth is not None else 0
    usage = await replace_play_usage(db, *frames.usage, seasons) if frames.usage is not None else 0
    background = (
        await replace_player_background(db, frames.background)
        if frames.background is not None
        else 0
    )
    linked = await apply_crosswalk(db, frames.ids)
    if frames.player_list is not None:
        linked += await link_from_player_list(db, frames.player_list)
    espn = await fill_espn_ids(db, frames.ids)
    await db.commit()
    result = {
        "games": games,
        "player_weeks": stats,
        "players_linked": linked,
        "espn_ids": espn,
        "injury_reports": injuries,
        "depth_chart_weeks": depth,
        "play_usage_weeks": usage,
        "player_background": background,
    }
    log.info("nflverse_ingested", seasons=list(seasons), **result)
    return result
