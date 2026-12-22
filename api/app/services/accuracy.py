"""The Accuracy screen (ADR-160): how the app's lineup calls did, and how close its projections
were compared with a simple guess, each player's own average so far this season.

Who counts (ADR-157): every player rostered in the league who played that week. A projection
counts if it was made before kickoff, or filled in afterwards for a week the app missed from what
was known before each game (`source = "backtest"`, ADR-087).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Literal

import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    InjuryReport,
    League,
    LeagueMembership,
    Matchup,
    NflGame,
    Player,
    PlayerWeekStats,
    Projection,
    ProjectionGrade,
    RosterEntry,
    Team,
)
from app.model.lineup import LineupPlayer
from app.model.lineup_calls import LineupCall, replayed_calls, saved_calls
from app.model.rest_of_season import last_fantasy_week
from app.model.scoring import scoring_key
from app.schemas import AccuracyCall, AccuracyCalls, AccuracyGuess, AccuracyOut
from app.services.lineup_log import LoggedLineup, lineup_logs
from app.services.past_weeks import weeks_to_fill
from app.services.versions import CURRENT_VERSION

KNOWN_OUT = ("Out", "Doubtful")  # the final injury report, published before the games


async def accuracy_view(db: AsyncSession, league: League, m: LeagueMembership) -> AccuracyOut:
    version, rows = await _graded_rows(db, league)
    games = (await db.scalars(select(NflGame).where(NflGame.season == league.season))).all()
    week = max((r["week"] for r in rows), default=0)
    left: dict[int, int] = defaultdict(int)
    for g in games:
        left[g.week] += g.home_score is None
    calls = None
    if m.my_team_id is not None:
        calls = await _calls(db, league, m.my_team_id, week, version, games)
    rules = league.season_rules or {}  # the league's own last week, not a fixed week 17
    last = last_fantasy_week(
        rules.get("playoff_week_start"),
        rules.get("playoff_teams"),
        rules.get("playoff_round", "one_week"),
    )
    inside = [r["p10"] <= r["actual"] <= r["p90"] for r in rows]
    return AccuracyOut(
        league_id=league.id,
        model_version=version,
        week=week or None,
        games_left=left[week],
        season_over=week >= last and not left[last],
        filling_in=bool(await weeks_to_fill(db, league)),
        rebuilt_weeks=sorted({r["week"] for r in rows if r["source"] == "backtest"}),
        calls=calls,
        in_range=round(sum(inside) / len(inside), 3) if inside else None,
        guess=against_guess(rows),
    )


def _version_order(version: str) -> tuple[int, ...]:
    """'1.10.0' sorts after '1.9.0'."""
    return tuple(int(x) if x.isdigit() else -1 for x in version.split("."))


async def _graded_rows(db: AsyncSession, league: League) -> tuple[str, list[dict[str, Any]]]:
    """The graded projections that count, for one model version: the current one, or until it has
    any, the newest that does (ADR-158). Versions are never mixed."""
    rostered = (
        select(RosterEntry.player_id)
        .join(Team, Team.id == RosterEntry.team_id)
        .where(Team.league_id == league.id)
    )
    counts = (
        Projection.scoring_key == (league.scoring_key or scoring_key(league.scoring_rules)),
        Projection.season == league.season,
        Projection.player_id.in_(rostered),
        or_(ProjectionGrade.genuine.is_(True), Projection.source == "backtest"),
    )
    versions = set(
        await db.scalars(
            select(Projection.model_version)
            .join(ProjectionGrade, ProjectionGrade.projection_id == Projection.id)
            .where(*counts)
            .distinct()
        )
    )
    version = CURRENT_VERSION
    if versions and version not in versions:
        version = max(versions, key=_version_order)
    found = await db.execute(
        select(
            Projection.player_id,
            Projection.week,
            Projection.points,
            Projection.p10,
            Projection.p90,
            Projection.source,
            ProjectionGrade.actual_points.label("actual"),
            Player.position,
        )
        .join(ProjectionGrade, ProjectionGrade.projection_id == Projection.id)
        .join(Player, Player.id == Projection.player_id)
        .outerjoin(
            PlayerWeekStats,
            (PlayerWeekStats.gsis_id == Player.gsis_id)
            & (PlayerWeekStats.season == Projection.season)
            & (PlayerWeekStats.week == Projection.week),
        )
        .where(
            *counts,
            Projection.model_version == version,
            # He played: a stat line exists. A defense always plays.
            or_(PlayerWeekStats.gsis_id.is_not(None), Player.position == "DEF"),
        )
    )
    return version, [dict(r) for r in found.mappings()]


def against_guess(rows: Sequence[Mapping[str, Any]]) -> AccuracyGuess | None:
    """Our miss against guessing each player's average in his earlier games this season. Only
    players with an earlier game are compared, so week 1 has no guess. None until one exists."""
    if not rows:
        return None
    df = pd.DataFrame(rows).sort_values(["player_id", "week"])
    by_player = df.groupby("player_id")["actual"]
    earlier = by_player.cumcount()
    average = (by_player.cumsum() - df["actual"]) / earlier.where(earlier > 0)
    df = df.assign(us=(df["points"] - df["actual"]).abs(), them=(average - df["actual"]).abs())[
        earlier > 0
    ]
    if df.empty:
        return None
    weekly = df.groupby("week")[["us", "them"]].mean()
    latest, season = weekly.iloc[-1], df[["us", "them"]].mean()
    return AccuracyGuess(
        won=int((weekly["us"] < weekly["them"]).sum()),
        lost=int((weekly["us"] > weekly["them"]).sum()),
        closer_pct=_closer(df),
        week_miss=round(float(latest["us"]), 1),
        week_guess_miss=round(float(latest["them"]), 1),
        season_miss=round(float(season["us"]), 1),
        season_guess_miss=round(float(season["them"]), 1),
        by_position={str(p): _closer(g) for p, g in df.groupby("position")},
    )


def _closer(df: pd.DataFrame) -> int:
    """How much smaller our miss is, in percent; below zero when the guess was closer."""
    them = float(df["them"].mean())
    return round(100 * (1 - float(df["us"].mean()) / them)) if them else 0


async def _calls(
    db: AsyncSession,
    league: League,
    team_id: int,
    week: int,
    version: str,
    games: Sequence[NflGame],
) -> AccuracyCalls:
    """Every lineup call through `week` whose two players' games are final."""
    entries: dict[int, list[RosterEntry]] = defaultdict(list)
    for e in await db.scalars(
        select(RosterEntry).where(RosterEntry.team_id == team_id, RosterEntry.week <= week)
    ):
        entries[e.week].append(e)
    points: dict[int, dict[str, float]] = {}
    for row in await db.scalars(
        select(Matchup).where(
            Matchup.league_id == league.id,
            Matchup.week <= week,
            or_(Matchup.home_team_id == team_id, Matchup.away_team_id == team_id),
        )
    ):
        home = row.home_team_id == team_id
        points[row.week] = (row.home_player_points if home else row.away_player_points) or {}
    ids = {e.player_id for es in entries.values() for e in es}
    players = {p.id: p for p in await db.scalars(select(Player).where(Player.id.in_(ids)))}
    teams = await _teams_by_week(db, league.season, players)
    game_of = {(g.week, t): g for g in games for t in (g.home, g.away)}
    replay = await _Replay.load(db, league, version, players)
    logs = await lineup_logs(db, team_id, week)

    calls: list[AccuracyCall] = []
    pending = 0
    checked = False
    for w in sorted(entries):
        got = points.get(w)
        if not got:
            continue  # the platform sent no scores for this week
        checked = w == week
        his_game = {
            e.player_id: game_of.get((w, teams.get((e.player_id, w), ""))) for e in entries[w]
        }
        history = logs.get(w, [])
        found: list[LineupCall]
        source: Literal["saved", "replay"]
        if _watched(history, [g.kickoff_at for g in games if g.week == w and g.kickoff_at]):
            final = {e.player_id: e.slot for e in entries[w] if e.is_starter}
            kickoffs = {p: g.kickoff_at for p, g in his_game.items() if g and g.kickoff_at}
            found, source = saved_calls(history, final, kickoffs), "saved"
        else:
            found, source = replay.week(league, w, entries[w], his_game), "replay"
        for c in found:
            both = [his_game.get(p) for p in (c.player_in, c.player_out) if p is not None]
            if any(g is not None and g.home_score is None for g in both):
                pending += w == week
                continue
            if c.player_in not in players or (c.player_out and c.player_out not in players):
                continue  # dropped from the roster since: his points are not stored
            points_in = float(got.get(str(c.player_in), 0.0))
            points_out = float(got.get(str(c.player_out), 0.0)) if c.player_out else 0.0
            calls.append(
                AccuracyCall(
                    week=w,
                    player_in=players[c.player_in].name,
                    player_out=players[c.player_out].name if c.player_out else None,
                    points_in=round(points_in, 1),
                    points_out=round(points_out, 1),
                    gain=round(points_in - points_out, 1),
                    source=source,
                    made=c.made,
                )
            )
    return AccuracyCalls(
        right=sum(c.gain > 0 for c in calls),
        wrong=sum(c.gain <= 0 for c in calls),
        points=round(sum(c.gain for c in calls), 1),
        pending=pending,
        week_checked=checked,
        calls=calls,
    )


def _watched(history: Sequence[LoggedLineup], kickoffs: Sequence[datetime]) -> bool:
    """The app was saving calls before most of the week's games started; otherwise the week is
    replayed, so a history that began late can't hide the week's earlier calls."""
    if not history or not kickoffs:
        return False
    return history[0].taken_at < sorted(kickoffs)[len(kickoffs) // 2]


async def _teams_by_week(
    db: AsyncSession, season: int, players: Mapping[int, Player]
) -> dict[tuple[int, int], str]:
    """(player, week) -> his NFL team then: from his stat line, else his team today."""
    gsis = {p.gsis_id: p.id for p in players.values() if p.gsis_id}
    out = {(p.id, w): p.nfl_team or "" for p in players.values() for w in range(1, 19)}
    rows = await db.execute(
        select(PlayerWeekStats.gsis_id, PlayerWeekStats.week, PlayerWeekStats.team).where(
            PlayerWeekStats.season == season, PlayerWeekStats.gsis_id.in_(list(gsis))
        )
    )
    for gid, week, team in rows:
        if team:
            out[(gsis[gid], week)] = team
    return out


class _Replay:
    """What the app knew before each past game, to replay the Lineup screen's calls on it."""

    def __init__(
        self,
        players: Mapping[int, Player],
        projections: Mapping[tuple[int, int], tuple[float, float | None, float | None]],
        known_out: set[tuple[str, int]],
    ) -> None:
        self.players, self.projections, self.known_out = players, projections, known_out

    @classmethod
    async def load(
        cls, db: AsyncSession, league: League, version: str, players: Mapping[int, Player]
    ) -> _Replay:
        rows = await db.execute(
            select(
                Projection.player_id,
                Projection.week,
                Projection.points,
                Projection.p_play,
                Projection.expected,
            ).where(
                Projection.season == league.season,
                Projection.scoring_key == (league.scoring_key or scoring_key(league.scoring_rules)),
                Projection.model_version == version,
                Projection.player_id.in_(list(players)),
            )
        )
        reports = await db.execute(
            select(InjuryReport.gsis_id, InjuryReport.week).where(
                InjuryReport.season == league.season,
                InjuryReport.gsis_id.in_([p.gsis_id for p in players.values() if p.gsis_id]),
                or_(InjuryReport.report_status.in_(KNOWN_OUT), InjuryReport.roster_status == "RES"),
            )
        )
        return cls(
            players,
            {(p, w): (points, chance, expected) for p, w, points, chance, expected in rows},
            {(gid, w) for gid, w in reports},
        )

    def week(
        self,
        league: League,
        week: int,
        entries: Sequence[RosterEntry],
        his_game: Mapping[int, NflGame | None],
    ) -> list[LineupCall]:
        roster = []
        for e in entries:
            p = self.players[e.player_id]
            known = self.projections.get((p.id, week))
            points, chance, expected = known or (0.0, None, None)
            # Past weeks hold no projection for a player who did not play. If that was known
            # before the game (bye, injury report) he is worth 0. If he was scratched late, using
            # it would be hindsight: he stays where he was and no call can touch him.
            surprise = (
                known is None
                and his_game.get(p.id) is not None
                and (p.gsis_id or "", week) not in self.known_out
            )
            roster.append(
                LineupPlayer(
                    player_id=p.id,
                    position=p.position or "",
                    points=points,
                    current_slot=e.slot,
                    locked=surprise,
                    p_play=1.0 if chance is None else chance,
                    expected=expected,
                )
            )
        return replayed_calls(league.roster_slots, roster)
