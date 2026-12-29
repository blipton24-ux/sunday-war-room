"""The platform-agnostic league interface (ADR-006, docs/Concepts/Adapter-Pattern.md).

Everything outside `app/adapters/` sees only these types, never a platform's raw JSON.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

Platform = Literal["sleeper", "espn", "yahoo"]

# Lineup slots Sunday War Room understands. Platforms map their names onto these.
STARTER_SLOTS = {"QB", "RB", "WR", "TE", "K", "DEF", "FLEX", "SUPER_FLEX", "REC_FLEX", "WRRB_FLEX"}
BENCH, IR, TAXI = "BN", "IR", "TAXI"


class AdapterError(Exception):
    """The platform couldn't be reached or refused the request (retryable)."""


class AdapterSchemaError(AdapterError):
    """The platform's response no longer has the shape we expect: fail loudly, don't guess."""


class NotFoundOnPlatform(AdapterError):
    """The username / league id doesn't exist on the platform."""


class AuthRequired(AdapterError):
    """The league is private and we were not given credentials (ADR-051)."""


class CredentialsInvalid(AdapterError):
    """The platform refused the credentials we have: expired, revoked or wrong (reconnect)."""


class UnsupportedLeague(AdapterError):
    """A league we cannot represent yet (e.g. category scoring). Reported at connect time."""


@dataclass(frozen=True)
class PlatformUser:
    external_user_id: str
    username: str
    display_name: str


@dataclass(frozen=True)
class LeagueRef:
    platform: Platform
    external_id: str
    season: int
    name: str
    total_teams: int | None = None


WaiverKind = Literal["rolling", "reverse_standings", "faab", "none"]
LeagueKind = Literal["redraft", "keeper", "dynasty"]
PlayoffRound = Literal["one_week", "two_week_final", "two_week_rounds"]
# How teams level on record are ordered; after head-to-head it is points scored.
Tiebreaker = Literal["points_for", "head_to_head"]


@dataclass(frozen=True)
class WaiverRules:
    """How a league hands out players (ADR-046). Platforms map their settings onto this."""

    kind: WaiverKind
    budget: int | None = None  # FAAB budget per team; None unless kind == "faab"
    min_bid: int = 0
    # Days a dropped player stays on waivers before becoming a free agent.
    clear_days: int = 0
    # Day of the week waivers run (0 = Monday ... 6 = Sunday), None if not weekly.
    weekly_day: int | None = None
    # Daily waivers: unclaimed players clear every day at `daily_hour` (league's local hour).
    daily: bool = False
    daily_hour: int | None = None
    # The platform's raw values, kept so an unclear mapping can be checked later.
    raw: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class SeasonRules:
    kind: LeagueKind = "redraft"
    start_week: int = 1
    playoff_week_start: int | None = None  # first fantasy playoff week; None = no playoffs
    playoff_teams: int | None = None
    # one_week: one week per round · two_week_final: the final spans two weeks ·
    # two_week_rounds: every round spans two weeks
    playoff_round: PlayoffRound = "one_week"
    trade_deadline: int | None = None  # last week trades are allowed; None = no deadline
    trades_allowed: bool = True
    tiebreaker: Tiebreaker = "points_for"
    divisions: int = 0  # 0: none; otherwise each division's leader is seeded first
    playoff_reseed: bool = False  # the best seed left plays the worst each round
    median_game: bool = False  # a second game every week, against the league's median score
    # A rule the season simulation can't follow, in plain words; None: all of them are known.
    unsupported: str | None = None


@dataclass(frozen=True)
class LeagueData:
    ref: LeagueRef
    avatar_url: str | None
    # Platform rule name -> points. Interpreted by app/model/scoring.py for this platform.
    scoring_rules: dict[str, float]
    # One entry per lineup position in order, e.g. ["QB","RB","RB",...,"BN","BN"].
    roster_slots: list[str]
    status: str  # pre_draft / drafting / in_season / complete
    waivers: WaiverRules = field(default_factory=lambda: WaiverRules("none"))
    season_rules: SeasonRules = field(default_factory=SeasonRules)


@dataclass(frozen=True)
class PlayerHint:
    """What a platform says about a player besides his id; used only when the id has no match."""

    name: str
    position: str | None
    team: str | None


@dataclass(frozen=True)
class RosterSpot:
    player_external_id: str
    slot: str  # one of STARTER_SLOTS, or BN / IR / TAXI
    is_starter: bool
    # Name, position and team, for platforms whose ids our player list may not know (ESPN).
    hint: PlayerHint | None = field(default=None, compare=False)


@dataclass(frozen=True)
class TeamData:
    external_id: str
    owner_external_id: str | None
    name: str
    owner_name: str | None
    avatar_url: str | None
    wins: int
    losses: int
    ties: int
    roster: list[RosterSpot] = field(default_factory=list)
    waiver_position: int | None = None  # claim order; 1 = first
    waiver_budget_used: int | None = None  # FAAB spent so far
    points_for: float = 0.0  # fantasy points scored in the standings games so far
    division: int | None = None


@dataclass(frozen=True)
class MatchupData:
    week: int
    matchup_key: str | None  # teams sharing a key play each other; None = bye/no opponent
    team_external_id: str
    points: float | None
    # Starters actually set for that week (historical weeks), in slot order.
    roster: list[RosterSpot] = field(default_factory=list)
    # Fantasy points so far per player, scored by the platform with the league's rules.
    player_points: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ScheduledGame:
    """One regular-season pairing, played or not."""

    week: int
    home_external_id: str
    away_external_id: str | None  # None: a bye


@dataclass(frozen=True)
class BracketGame:
    """One game on the way to the title. Consolation and placing games are not listed."""

    round: int  # 1 = the first playoff round
    team_external_id: str
    opponent_external_id: str | None  # None: a bye
    winner_external_id: str | None  # None: not decided yet


@dataclass(frozen=True)
class Bracket:
    games: tuple[BracketGame, ...]
    seeds: dict[str, int] = field(default_factory=dict)  # where the platform names them


TransactionKind = Literal["waiver", "free_agent", "trade", "commissioner"]


@dataclass(frozen=True)
class TransactionData:
    external_id: str
    kind: TransactionKind
    status: str  # complete / failed / pending
    week: int
    created_at: datetime
    # player external id -> team external id
    adds: dict[str, str] = field(default_factory=dict)
    drops: dict[str, str] = field(default_factory=dict)
    waiver_bid: int | None = None


@dataclass(frozen=True)
class PlayerData:
    external_id: str
    name: str
    position: str | None
    nfl_team: str | None
    status: str | None
    injury_status: str | None
    gsis_id: str | None
    espn_id: str | None
    yahoo_id: str | None
    depth_chart_order: int | None


@dataclass(frozen=True)
class NflState:
    season: int
    week: int
    season_type: str  # pre / regular / post / off


class LeagueAdapter(Protocol):
    """What every platform provides: one league's settings, teams, scores and moves."""

    platform: Platform

    async def fetch_league(self, external_id: str) -> LeagueData: ...
    async def fetch_teams(self, league: LeagueData) -> list[TeamData]: ...
    async def fetch_matchups(self, league: LeagueData, week: int) -> list[MatchupData]: ...
    async def fetch_transactions(self, league: LeagueData, week: int) -> list[TransactionData]: ...
    async def fetch_bracket(self, league_id: str) -> Bracket:
        """The playoff title bracket as it stands."""
        ...

    async def fetch_schedule(
        self, league: LeagueData, weeks: Sequence[int]
    ) -> list[ScheduledGame]: ...


class NflSource(Protocol):
    """The NFL-wide facts every platform shares: the master player list and the current week.

    Sleeper provides both for all platforms (ADR-053): its player list is the master list that
    platform ids are matched against, and its state endpoint is the single NFL clock.
    """

    async def fetch_players(self) -> list[PlayerData]: ...
    async def fetch_state(self) -> NflState: ...


class DiscoveryAdapter(Protocol):
    """Finding a user's leagues by username. Only platforms with public usernames (Sleeper).

    ESPN finds leagues from pasted cookies or a league link instead (ADR-051).
    """

    async def find_user(self, username: str) -> PlatformUser: ...
    async def find_leagues(self, user: PlatformUser, season: int) -> list[LeagueRef]: ...
