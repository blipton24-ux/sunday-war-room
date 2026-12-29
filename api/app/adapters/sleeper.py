"""Sleeper adapter: the only module that knows Sleeper's URLs and JSON shapes.

Sleeper's API is public and read-only (no login): https://docs.sleeper.com
Raw responses are validated with pydantic models below. A missing *required* field raises
AdapterSchemaError (fail loudly); optional fields default to None (fail softly).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, cast

import httpx
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from app.adapters.base import (
    BENCH,
    IR,
    STARTER_SLOTS,
    TAXI,
    AdapterError,
    AdapterSchemaError,
    Bracket,
    BracketGame,
    LeagueData,
    LeagueKind,
    LeagueRef,
    MatchupData,
    NflState,
    NotFoundOnPlatform,
    Platform,
    PlatformUser,
    PlayerData,
    PlayoffRound,
    RosterSpot,
    ScheduledGame,
    SeasonRules,
    TeamData,
    TransactionData,
    TransactionKind,
    WaiverKind,
    WaiverRules,
)
from app.config import get_settings
from app.nfl_teams import canonical_team

BASE_URL = "https://api.sleeper.app/v1"
AVATAR_URL = "https://sleepercdn.com/avatars/thumbs/{}"
# Sleeper marks an empty starting slot with "0".
EMPTY_SLOT = "0"
FANTASY_POSITIONS = {"QB", "RB", "WR", "TE", "K", "DEF"}


# --------------------------------------------------------------------------- raw shapes
class _Raw(BaseModel):
    model_config = ConfigDict(extra="ignore")


class _User(_Raw):
    user_id: str
    username: str | None = None
    display_name: str | None = None


class _LeagueSettings(_Raw):
    # All optional: Sleeper omits settings a league never changed.
    type: int | None = None
    start_week: int | None = None
    playoff_week_start: int | None = None
    playoff_teams: int | None = None
    playoff_round_type: int | None = None
    trade_deadline: int | None = None
    disable_trades: int | None = None
    playoff_seed_type: int | None = None
    divisions: int | None = None
    league_average_match: int | None = None
    waiver_type: int | None = None
    waiver_budget: int | None = None
    waiver_bid_min: int | None = None
    waiver_clear_days: int | None = None
    waiver_day_of_week: int | None = None
    daily_waivers: int | None = None
    daily_waivers_hour: int | None = None


class _League(_Raw):
    league_id: str
    name: str
    season: str
    status: str
    avatar: str | None = None
    total_rosters: int | None = None
    scoring_settings: dict[str, float]
    roster_positions: list[str]
    settings: _LeagueSettings = _LeagueSettings()


class _LeagueUser(_Raw):
    user_id: str
    display_name: str | None = None
    avatar: str | None = None
    metadata: dict[str, Any] | None = None


class _RosterSettings(_Raw):
    wins: int = 0
    losses: int = 0
    ties: int = 0
    waiver_position: int | None = None
    waiver_budget_used: int | None = None
    fpts: int = 0  # whole points; the hundredths are sent apart
    fpts_decimal: int = 0
    division: int | None = None


class _Roster(_Raw):
    roster_id: int
    owner_id: str | None = None
    players: list[str] | None = None
    starters: list[str] | None = None
    reserve: list[str] | None = None
    taxi: list[str] | None = None
    settings: _RosterSettings


class _Matchup(_Raw):
    roster_id: int
    matchup_id: int | None = None
    points: float | None = None
    starters: list[str] | None = None
    players: list[str] | None = None
    players_points: dict[str, float] | None = None


class _TxSettings(_Raw):
    waiver_bid: int | None = None


class _BracketMatch(_Raw):
    r: int
    m: int
    t1: int | None = None
    t2: int | None = None
    w: int | None = None
    p: int | None = None
    t1_from: dict[str, int] | None = None
    t2_from: dict[str, int] | None = None


class _Transaction(_Raw):
    transaction_id: str
    type: str
    status: str
    leg: int
    created: int  # milliseconds since the epoch
    adds: dict[str, int] | None = None
    drops: dict[str, int] | None = None
    settings: _TxSettings | None = None


class _Player(_Raw):
    player_id: str
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    position: str | None = None
    fantasy_positions: list[str] | None = None
    team: str | None = None
    status: str | None = None
    injury_status: str | None = None
    gsis_id: str | None = None
    espn_id: int | str | None = None
    yahoo_id: int | str | None = None
    depth_chart_order: int | None = None


class _State(_Raw):
    season: str
    week: int
    season_type: str


def _parse(model: Any, data: Any, what: str) -> Any:
    try:
        return TypeAdapter(model).validate_python(data)
    except ValidationError as exc:
        raise AdapterSchemaError(f"Sleeper {what} response changed shape: {exc}") from exc


# --------------------------------------------------------------------------- adapter
class SleeperAdapter:
    platform: Platform = "sleeper"

    def __init__(self, client: httpx.AsyncClient | None = None, *, retries: int = 3) -> None:
        self._client = client or httpx.AsyncClient(
            base_url=get_settings().sleeper_base_url,
            timeout=httpx.Timeout(20.0, connect=5.0),
            headers={"User-Agent": "SundayWarRoom/0.1"},
        )
        self._retries = retries

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str) -> Any:
        """GET with small retries on network errors, 429 and 5xx. Returns parsed JSON."""
        delay = 0.5
        for attempt in range(self._retries + 1):
            try:
                resp = await self._client.get(path)
            except httpx.TransportError as exc:
                if attempt == self._retries:
                    raise AdapterError(f"Sleeper unreachable: {exc}") from exc
            else:
                if resp.status_code == 200:
                    return resp.json()
                if resp.status_code == 404:
                    raise NotFoundOnPlatform(path)
                if resp.status_code not in (429, 500, 502, 503, 504) or attempt == self._retries:
                    raise AdapterError(f"Sleeper {path} -> HTTP {resp.status_code}")
            await asyncio.sleep(delay)
            delay *= 2
        raise AssertionError("unreachable")

    # -- users & leagues -------------------------------------------------------
    async def find_user(self, username: str) -> PlatformUser:
        data = await self._get(f"/user/{username.strip()}")
        if data is None:  # Sleeper answers 200 + null for unknown usernames
            raise NotFoundOnPlatform(f"Sleeper user {username!r}")
        u: _User = _parse(_User, data, "user")
        return PlatformUser(
            external_user_id=u.user_id,
            username=u.username or username,
            display_name=u.display_name or u.username or username,
        )

    async def find_leagues(self, user: PlatformUser, season: int) -> list[LeagueRef]:
        data = await self._get(f"/user/{user.external_user_id}/leagues/nfl/{season}") or []
        leagues: list[_League] = _parse(list[_League], data, "user leagues")
        return [
            LeagueRef("sleeper", lg.league_id, int(lg.season), lg.name, lg.total_rosters)
            for lg in leagues
        ]

    async def fetch_league(self, external_id: str) -> LeagueData:
        data = await self._get(f"/league/{external_id}")
        if data is None:
            raise NotFoundOnPlatform(f"Sleeper league {external_id}")
        lg: _League = _parse(_League, data, "league")
        return LeagueData(
            ref=LeagueRef("sleeper", lg.league_id, int(lg.season), lg.name, lg.total_rosters),
            avatar_url=AVATAR_URL.format(lg.avatar) if lg.avatar else None,
            scoring_rules=dict(lg.scoring_settings),
            roster_slots=list(lg.roster_positions),
            status=lg.status,
            waivers=waiver_rules(lg.settings),
            season_rules=season_rules(lg.settings),
        )

    # -- teams -----------------------------------------------------------------
    async def fetch_teams(self, league: LeagueData) -> list[TeamData]:
        lid = league.ref.external_id
        rosters_raw, users_raw = await asyncio.gather(
            self._get(f"/league/{lid}/rosters"), self._get(f"/league/{lid}/users")
        )
        rosters: list[_Roster] = _parse(list[_Roster], rosters_raw or [], "rosters")
        users: dict[str, _LeagueUser] = {
            u.user_id: u for u in _parse(list[_LeagueUser], users_raw or [], "league users")
        }

        teams = []
        for r in rosters:
            owner = users.get(r.owner_id) if r.owner_id else None
            team_name = (owner.metadata or {}).get("team_name") if owner else None
            owner_name = owner.display_name if owner else None
            teams.append(
                TeamData(
                    external_id=str(r.roster_id),
                    owner_external_id=r.owner_id,
                    name=team_name or owner_name or f"Team {r.roster_id}",
                    owner_name=owner_name,
                    avatar_url=AVATAR_URL.format(owner.avatar) if owner and owner.avatar else None,
                    wins=r.settings.wins,
                    losses=r.settings.losses,
                    ties=r.settings.ties,
                    waiver_position=r.settings.waiver_position,
                    waiver_budget_used=r.settings.waiver_budget_used,
                    points_for=r.settings.fpts + r.settings.fpts_decimal / 100,
                    division=r.settings.division,
                    roster=build_roster(
                        league.roster_slots, r.starters, r.players, r.reserve, r.taxi
                    ),
                )
            )
        return teams

    async def fetch_matchups(self, league: LeagueData, week: int) -> list[MatchupData]:
        data = await self._get(f"/league/{league.ref.external_id}/matchups/{week}") or []
        rows: list[_Matchup] = _parse(list[_Matchup], data, "matchups")
        return [
            MatchupData(
                week=week,
                matchup_key=str(m.matchup_id) if m.matchup_id is not None else None,
                team_external_id=str(m.roster_id),
                points=m.points,
                roster=build_roster(league.roster_slots, m.starters, m.players, None, None),
                player_points=dict(m.players_points or {}),
            )
            for m in rows
        ]

    async def fetch_schedule(self, league: LeagueData, weeks: Sequence[int]) -> list[ScheduledGame]:
        """Pairings for `weeks`, one request each. A week not paired yet gives nothing."""
        games: list[ScheduledGame] = []
        for week in weeks:
            data = await self._get(f"/league/{league.ref.external_id}/matchups/{week}") or []
            rows: list[_Matchup] = _parse(list[_Matchup], data, "matchups")
            if all(m.matchup_id is None for m in rows):
                continue
            pairs: dict[int, list[int]] = {}
            for m in sorted(rows, key=lambda r: r.roster_id):
                if m.matchup_id is None:
                    games.append(ScheduledGame(week, str(m.roster_id), None))
                else:
                    pairs.setdefault(m.matchup_id, []).append(m.roster_id)
            for ids in pairs.values():
                away = str(ids[1]) if len(ids) > 1 else None
                games.append(ScheduledGame(week, str(ids[0]), away))
        return games

    async def fetch_bracket(self, league_id: str) -> Bracket:
        """Sleeper's winners bracket also holds placing games: those fed by a loser, and those
        with a place other than first."""
        data = await self._get(f"/league/{league_id}/winners_bracket") or []
        rows: list[_BracketMatch] = _parse(list[_BracketMatch], data, "winners bracket")
        aside: set[int] = set()
        games: list[BracketGame] = []
        for m in sorted(rows, key=lambda r: (r.r, r.m)):
            feeds = [m.t1_from or {}, m.t2_from or {}]
            if m.p not in (None, 1) or any("l" in f or f.get("w") in aside for f in feeds):
                aside.add(m.m)
            else:
                named = [str(t) for t in (m.t1, m.t2) if t is not None]
                if named:  # one name: a team with a bye, its opponent not decided yet
                    opponent = named[1] if len(named) > 1 else None
                    winner = None if m.w is None else str(m.w)
                    games.append(BracketGame(m.r, named[0], opponent, winner))
        return Bracket(tuple(games))

    async def fetch_transactions(self, league: LeagueData, week: int) -> list[TransactionData]:
        """Adds, drops, claims and trades processed in one week ("leg") of the league."""
        path = f"/league/{league.ref.external_id}/transactions/{week}"
        data = await self._get(path) or []
        rows: list[_Transaction] = _parse(list[_Transaction], data, "transactions")
        return [
            TransactionData(
                external_id=t.transaction_id,
                kind=cast(TransactionKind, t.type) if t.type in _TX_KINDS else "commissioner",
                status=t.status,
                week=t.leg,
                created_at=datetime.fromtimestamp(t.created / 1000, UTC),
                adds={pid: str(rid) for pid, rid in (t.adds or {}).items()},
                drops={pid: str(rid) for pid, rid in (t.drops or {}).items()},
                waiver_bid=t.settings.waiver_bid if t.settings else None,
            )
            for t in rows
        ]

    # -- NFL-wide --------------------------------------------------------------
    async def fetch_players(self) -> list[PlayerData]:
        """Every NFL player Sleeper knows (~5 MB). Call at most once a day (Sleeper's ask).

        Sleeper's own gsis_id/espn_id fields are sparse (most players lack them), so they are
        only a fallback: the authoritative crosswalk comes from nflverse (app/sources/nflverse.py).
        """
        data = await self._get("/players/nfl")
        if not isinstance(data, dict) or not data:
            raise AdapterSchemaError("Sleeper players response is not a non-empty object")
        out = []
        for pid, raw in data.items():
            p: _Player = _parse(
                _Player, {**raw, "player_id": raw.get("player_id") or pid}, "player"
            )
            position = fantasy_position(p.position, p.fantasy_positions)
            if position is None:
                continue
            name = p.full_name or " ".join(x for x in (p.first_name, p.last_name) if x) or pid
            out.append(
                PlayerData(
                    external_id=p.player_id,
                    name=name,
                    position=position,
                    nfl_team=canonical_team(p.team),
                    status=p.status,
                    injury_status=p.injury_status,
                    gsis_id=(p.gsis_id or "").strip() or None,
                    espn_id=str(p.espn_id) if p.espn_id else None,
                    yahoo_id=str(p.yahoo_id) if p.yahoo_id else None,
                    depth_chart_order=p.depth_chart_order,
                )
            )
        return out

    async def fetch_state(self) -> NflState:
        s: _State = _parse(_State, await self._get("/state/nfl"), "state")
        return NflState(season=int(s.season), week=s.week, season_type=s.season_type)


_TX_KINDS = {"waiver", "free_agent", "trade", "commissioner"}
# Sleeper's settings.waiver_type and settings.type codes.
_WAIVER_KINDS: dict[int, WaiverKind] = {0: "rolling", 1: "reverse_standings", 2: "faab"}
_LEAGUE_KINDS: dict[int, LeagueKind] = {0: "redraft", 1: "keeper", 2: "dynasty"}
_PLAYOFF_ROUNDS: dict[int, PlayoffRound] = {
    0: "one_week",
    1: "two_week_final",
    2: "two_week_rounds",
}


def waiver_rules(st: _LeagueSettings) -> WaiverRules:
    """Sleeper's waiver settings in our terms. Unknown codes are kept in `raw`, never guessed."""
    kind = _WAIVER_KINDS.get(st.waiver_type if st.waiver_type is not None else 0, "rolling")
    raw = {
        k: v
        for k, v in st.model_dump().items()
        if (k.startswith("waiver") or k.startswith("daily")) and v is not None
    }
    return WaiverRules(
        kind=kind,
        budget=st.waiver_budget if kind == "faab" else None,
        min_bid=st.waiver_bid_min or 0,
        clear_days=st.waiver_clear_days or 0,
        weekly_day=st.waiver_day_of_week,
        daily=bool(st.daily_waivers),
        daily_hour=st.daily_waivers_hour if st.daily_waivers else None,
        raw=raw,
    )


def season_rules(st: _LeagueSettings) -> SeasonRules:
    seed_type = st.playoff_seed_type or 0  # 0: fixed bracket, 1: reseeded each round
    return SeasonRules(
        divisions=st.divisions if st.divisions and st.divisions > 1 else 0,
        playoff_reseed=seed_type == 1,
        median_game=bool(st.league_average_match),
        unsupported=None if seed_type in (0, 1) else "playoff seeding",
        kind=_LEAGUE_KINDS.get(st.type if st.type is not None else 0, "redraft"),
        start_week=st.start_week or 1,
        playoff_week_start=st.playoff_week_start or None,
        playoff_teams=st.playoff_teams or None,
        playoff_round=_PLAYOFF_ROUNDS.get(st.playoff_round_type or 0, "one_week"),
        # Sleeper uses 0 (or a week past the season) for "no deadline".
        trade_deadline=st.trade_deadline if st.trade_deadline and st.trade_deadline <= 18 else None,
        trades_allowed=not st.disable_trades,
    )


def fantasy_position(position: str | None, eligible: list[str] | None) -> str | None:
    """The position a player is scored at, or None if they can't be started in fantasy.

    Usually `position`; for two-way players (e.g. listed "DB" but WR-eligible) it's the first
    fantasy-eligible position Sleeper lists.
    """
    if position in FANTASY_POSITIONS:
        return position
    return next((p for p in eligible or [] if p in FANTASY_POSITIONS), None)


def build_roster(
    roster_slots: list[str],
    starters: list[str] | None,
    players: list[str] | None,
    reserve: list[str] | None,
    taxi: list[str] | None,
) -> list[RosterSpot]:
    """Turn Sleeper's parallel lists into slot assignments.

    `starters` lines up with the non-bench entries of `roster_positions`; "0" is an empty slot.
    Everyone else on the roster is bench, IR (reserve) or taxi.
    """
    starter_slots = [s for s in roster_slots if s in STARTER_SLOTS]
    spots: list[RosterSpot] = []
    starters = starters or []
    if len(starters) > len(starter_slots):
        raise AdapterSchemaError(
            f"{len(starters)} starters but only {len(starter_slots)} starting slots"
        )
    for slot, pid in zip(starter_slots, starters, strict=False):
        if pid and pid != EMPTY_SLOT:
            spots.append(RosterSpot(pid, slot, True))

    placed = {s.player_external_id for s in spots}
    for pid in reserve or []:
        if pid not in placed:
            spots.append(RosterSpot(pid, IR, False))
            placed.add(pid)
    for pid in taxi or []:
        if pid not in placed:
            spots.append(RosterSpot(pid, TAXI, False))
            placed.add(pid)
    for pid in players or []:
        if pid not in placed:
            spots.append(RosterSpot(pid, BENCH, False))
            placed.add(pid)
    return spots
