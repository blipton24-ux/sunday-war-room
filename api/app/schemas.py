"""Response/request shapes: these become the OpenAPI schema and the generated TS client."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorOut(Schema):
    """Every error the API returns has this shape (app/errors.py)."""

    detail: str
    code: str  # stable machine-readable code, e.g. league_not_found, rate_limited


class MembershipOut(Schema):
    league_id: int
    league_name: str
    platform: str
    season: int
    my_team_id: int | None
    last_synced_at: datetime | None


class PlatformOut(Schema):
    """A connected platform account. Never carries the stored credentials."""

    platform: str  # sleeper / espn / yahoo
    display_name: str | None
    # ok / pending (just saved, not yet checked) / needs_reconnect (the platform refused them) /
    # disconnected (the user removed them)
    status: str


class MeOut(Schema):
    id: int
    email: str | None
    name: str | None
    image: str | None
    plan: str
    sleeper_username: str | None
    platforms: list[PlatformOut]
    memberships: list[MembershipOut]
    # P4 step 10g (ADR-081): an owner may preview the unshipped model on his screens.
    is_owner: bool = False
    preview_model: bool = False
    # the unshipped version an owner can preview; None when nothing is in shadow
    preview_version: str | None = None


class PreviewIn(Schema):
    on: bool


class JobAccepted(Schema):
    job_id: str
    status: str


class JobOut(Schema):
    job_id: str
    kind: str
    status: str  # queued / running / done / failed
    league_id: int | None
    error: str | None
    result: dict[str, Any] | None
    created_at: datetime
    finished_at: datetime | None


class SleeperConnectIn(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.\-]+$")


class EspnProbeIn(BaseModel):
    """A pasted league link (or just the league id): is the league public?"""

    link: str = Field(min_length=1, max_length=500)


class EspnCredentialsIn(BaseModel):
    """The two ESPN cookies (ADR-051). SecretStr keeps them out of validation-error echoes."""

    espn_s2: SecretStr = Field(min_length=20, max_length=2000)
    swid: SecretStr = Field(min_length=36, max_length=60)


class FollowLeagueIn(BaseModel):
    platform: Literal["sleeper", "espn"]
    external_id: str = Field(pattern=r"^\d{1,32}$")


class LeagueOut(Schema):
    id: int
    platform: str
    external_id: str
    season: int
    name: str
    avatar_url: str | None
    current_week: int | None
    my_team_id: int | None
    last_synced_at: datetime | None
    sync_status: str | None  # status of the newest sync run
    # True when this user's own platform login can't be used: reconnect to see the league.
    needs_reconnect: bool = False
    # True when that is because the user disconnected on purpose, not an expiry (ADR-164).
    disconnected: bool = False


class FollowLeagueOut(Schema):
    league: LeagueOut
    job_id: str


class SetMyTeamIn(BaseModel):
    my_team_id: int


class TeamOut(Schema):
    id: int
    # The platform's own id for the team (ESPN's team id): lets onboarding preselect the team ESPN
    # says is the user's.
    external_id: str
    name: str
    owner_name: str | None
    # The platform's user id of the owner: lets onboarding pre-select the user's own team.
    owner_external_id: str | None
    avatar_url: str | None
    wins: int
    losses: int
    ties: int


# --------------------------------------------------------------------------- projections & views
class Factor(Schema):
    name: str  # baseline / opponent / role / depth / injury / bye
    value: float
    effect: float  # points this step added (+) or removed (-)
    note: str


class ProjectionOut(Schema):
    points: float
    p10: float
    p50: float
    p90: float
    frozen: bool
    computed_at: datetime
    model_version: str
    # Model 2.0.0 (ADR-068): the chance he plays and points x that chance; null for 1.0.0.
    p_play: float | None = None
    expected: float | None = None


class NewsOut(Schema):
    """A Rotowire note from ESPN, shown beside the projection; never a model input (ADR-083).
    `this_week`: posted since his team's last game; else an older note about his current injury."""

    headline: str
    story: str
    published: datetime
    this_week: bool


class PlayerLine(Schema):
    player_id: int
    name: str
    position: str | None
    nfl_team: str | None
    headshot_url: str | None
    slot: str
    injury_status: str | None
    opponent: str | None  # "@KC" / "vs KC"; None = bye
    kickoff_at: datetime | None
    game_status: Literal["upcoming", "in_progress", "final", "bye"]
    projection: ProjectionOut | None
    # Final games: nflverse stats when published, else the platform's points (P2 live).
    actual_points: float | None
    # P2 live game day (ADR-044): points so far from the platform, ESPN's game state.
    live_points: float | None = None
    game_detail: str | None = None  # e.g. "4:12 - 3rd", "Halftime"
    has_ball: bool = False
    remaining_fraction: float | None = None  # share of his game still to play
    news: NewsOut | None = None  # ADR-083
    # His last practice this week on the official report: Full, Limited or Did not practice
    # (last week's before this week's first report). P4 step 10g.
    practice: str | None = None


class TeamSide(Schema):
    team_id: int
    name: str
    owner_name: str | None
    avatar_url: str | None
    record: str
    score: float | None  # as of the last Sleeper sync
    projected_total: float  # final games' actual points + everyone else's projection
    starters: list[PlayerLine]
    bench: list[PlayerLine] = []  # Matchup's folded Benches (ADR-131)


class WinOutlook(Schema):
    win_probability: float  # my chance, 0-1
    my_median: float
    opponent_median: float
    my_range: tuple[float, float]  # p10, p90 of my total
    opponent_range: tuple[float, float]


class MatchupOut(Schema):
    league_id: int
    week: int
    as_of: datetime | None
    model_version: str
    slots: list[str]  # the league's starting slots in order, so screens can show an empty one
    me: TeamSide
    opponent: TeamSide | None  # None = no opponent this week
    # False when the user opened another pair in the league from Around the league (ADR-132).
    mine: bool = True
    outlook: WinOutlook | None
    unsupported_rules: list[str]
    # P2 live game day: any starter's game in progress; screens poll while this is true.
    live: bool = False
    # Where "time left" comes from: ESPN's game clock, or (if it's down) kickoff time.
    clock_source: Literal["scoreboard", "kickoff_estimate"] | None = None
    scores_updated_at: datetime | None = None


class ScoreboardTeam(Schema):
    team_id: int
    name: str
    avatar_url: str | None
    record: str
    score: float | None
    projected_total: float


class ScoreboardGame(Schema):
    """One matchup of the week on Around the league (ADR-132)."""

    home: ScoreboardTeam
    away: ScoreboardTeam
    win_probability: float  # the home team's chance, 0-1
    state: Literal["upcoming", "live", "final"]
    mine: bool  # the user's own matchup


class ScoreboardOut(Schema):
    league_id: int
    week: int
    games: list[ScoreboardGame]  # the user's own game first, then the league's order


class SwapOut(Schema):
    slot: str
    player_in: PlayerLine
    player_out: PlayerLine | None
    gain: float


class MoveOut(Schema):
    """A starter who changes slot, e.g. a Questionable WR to FLEX so more positions can replace
    him if he is ruled out late (ADR-082)."""

    player: PlayerLine
    from_slot: str
    to_slot: str


class QuestionablePlanOut(Schema):
    """Start/sit advice for a player who may not play (ADR-082). `kind`: start_if_active,
    decided_start, decided_bench, benched_low_chance."""

    player: PlayerLine
    kind: str
    slot: str | None
    p_play: float
    status_due: datetime | None
    fallback: PlayerLine | None
    advice: str


class LineupOut(Schema):
    league_id: int
    week: int
    as_of: datetime | None
    model_version: str
    slots: list[str]  # the league's starting slots in order, so screens can show an empty one
    starters: list[PlayerLine]
    bench: list[PlayerLine]
    optimal: list[tuple[str, int | None]]  # (slot, player_id) in league slot order
    swaps: list[SwapOut]
    moves: list[MoveOut] = []
    questionable: list[QuestionablePlanOut] = []
    current_points: float
    optimal_points: float
    win_probability_current: float | None
    win_probability_optimal: float | None


class GameLine(Schema):
    week: int
    opponent: str | None
    points: float


class UpcomingGame(Schema):
    """One week of the player sheet's Coming up (ADR-150); no opponent on a bye."""

    week: int
    opponent: str | None
    home: bool | None
    points: float | None  # his projection that week
    # How the defense does against his position this season: the third allowing the most
    # points is easy, the third allowing the least is tough; None too early to say.
    matchup: Literal["easy", "fair", "tough"] | None


class UsageStat(Schema):
    """A game's worth of one kind of usage: his last 3 games against his season (ADR-150)."""

    key: Literal["snaps", "carries", "targets", "red_zone"]  # snaps: share of offense snaps
    recent: float
    season: float


class SeasonOut(Schema):
    games: list[GameLine]  # every game this season before the week, scored with league rules
    stats_through: int | None  # the latest week with stats loaded: later weeks are unknown
    bye_week: int | None
    rank: int | None  # by season points among players at his position
    coming_up: list[UpcomingGame]
    usage: list[UsageStat]


class PlayerProjectionOut(Schema):
    player: PlayerLine
    factors: list[Factor]
    season: SeasonOut
    unsupported_rules: list[str]


class AccuracyCall(Schema):
    week: int
    player_in: str
    player_out: str | None  # None: the spot was empty
    points_in: float
    points_out: float
    gain: float
    # saved: the app's own advice, kept at the time; replay: worked out afterwards (ADR-156)
    source: Literal["saved", "replay"]
    made: bool | None  # saved calls only: the manager made the swap


class AccuracyCalls(Schema):
    right: int
    wrong: int
    points: float  # what every call together was worth
    pending: int  # calls in the latest week whose games are not final yet
    week_checked: bool  # False: the platform sent no scores for the latest week
    calls: list[AccuracyCall]  # oldest first


class AccuracyGuess(Schema):
    """Against a simple guess: each player's average in his earlier games this season."""

    won: int  # weeks our average miss was smaller
    lost: int
    closer_pct: int  # how much smaller our miss is this season; below zero: larger
    week_miss: float  # points per player in the latest week
    week_guess_miss: float
    season_miss: float
    season_guess_miss: float
    by_position: dict[str, int]  # closer_pct for each position


class AccuracyOut(Schema):
    league_id: int
    model_version: str
    week: int | None  # the latest week with a graded game; None before the first
    games_left: int  # in that week
    season_over: bool
    filling_in: bool  # past weeks are on their way (ADR-159)
    rebuilt_weeks: list[int]  # weeks projected afterwards from what was known before (ADR-087)
    calls: AccuracyCalls | None  # None: the user has not picked a team
    in_range: float | None  # share of players who landed in the 80% range we gave
    guess: AccuracyGuess | None  # None until week 2


# --------------------------------------------------------------------------- P2: waivers
class PlayerRef(Schema):
    player_id: int
    name: str
    position: str | None
    nfl_team: str | None
    headshot_url: str | None
    injury_status: str | None


class WaiverPlayer(Schema):
    player: PlayerRef
    # lineup: he improves my best lineup; bench: he beats my weakest bench player (ADR-141)
    section: Literal["lineup", "bench"] = "lineup"
    # lineup: weighted points my best lineup gains over the horizon, after the drop;
    # bench: his weighted points minus the dropped bench player's
    gain: float
    gain_per_week: float
    points_per_week: float  # the player's own projection, averaged over the horizon
    # points per week over the last starter league-wide at his position (ADR-077)
    over_last_starter: float | None = None
    status: Literal["free_agent", "waivers"]
    on_waivers_until: datetime | None  # approximate; platforms run waivers at set times
    drop: PlayerRef | None  # who to drop to make room (None: an open roster spot)
    drop_points_per_week: float | None = None  # the dropped player's own points per week
    bid_low: int | None  # FAAB leagues only: a guide, not a prediction
    bid_high: int | None


class WaiversOut(Schema):
    league_id: int
    week: int
    horizon: Literal["ros", "week"]
    horizon_weeks: list[int]
    playoff_weeks: list[int]
    waiver_kind: Literal["rolling", "reverse_standings", "faab", "none"]
    faab_budget: int | None
    faab_remaining: int | None
    my_waiver_position: int | None  # 1 = first claim
    clear_days: int
    players: list[WaiverPlayer]
    ready: bool  # False until the worker has projected this league's free agents


# --------------------------------------------------------------------------- rankings
class RankedPlayer(Schema):
    player: PlayerRef
    position_rank: int  # 1 = best at his position, in this list's order
    points_per_week: float  # rest of season: averaged over the horizon; this week: the week
    over_last_starter: float | None  # points per week over the last starter (ADR-077)
    value: int | None  # rest of season only: 0-100, S-curve, best player 100 (ADR-091)
    team_name: str | None  # the fantasy team that has him; None = free agent
    is_mine: bool
    # This week only (owner, 2026-12-20): where his game stands (None: rest of season, or a bye)
    # and his points so far once it has started. Rostered players: the platform's points; free
    # agents: nflverse's once published, else None (the screen shows the projection).
    game_state: Literal["upcoming", "live", "final"] | None
    scored: float | None


class RankingsOut(Schema):
    league_id: int
    week: int
    horizon: Literal["ros", "week"]
    horizon_weeks: list[int]
    players: list[RankedPlayer]  # best first: ros by over_last_starter, week by points
    ready: bool  # False until the worker has projected this league


# --------------------------------------------------------------------------- P2: trades
class RosterPlayer(Schema):
    player: PlayerRef
    slot: str  # where he sits now: a starting slot, BN, IR or TAXI
    points_per_week: float  # rest-of-season projection, averaged over the horizon
    # points per week over the last starter league-wide at his position (ADR-077)
    over_last_starter: float | None = None


class TradeTeam(Schema):
    team_id: int
    name: str
    owner_name: str | None
    avatar_url: str | None
    is_mine: bool
    players: list[RosterPlayer]


class TradeRostersOut(Schema):
    league_id: int
    week: int
    horizon_weeks: list[int]
    league_kind: Literal["redraft", "keeper", "dynasty"]  # dynasty/keeper: this-season value only
    trades_allowed: bool
    trade_deadline: int | None
    deadline_passed: bool
    teams: list[TradeTeam]
    ready: bool


class TradeEvaluateIn(BaseModel):
    team_a_id: int
    team_b_id: int
    a_gives: list[int]  # player ids from team A
    b_gives: list[int]  # player ids from team B


class LineupSlot(Schema):
    slot: str
    player: PlayerRef | None
    points_per_week: float


class TradeSideOut(Schema):
    team_id: int
    name: str
    gives: list[PlayerRef]
    gets: list[PlayerRef]
    before_per_week: float  # best-lineup points per week over the rest of the season
    after_per_week: float
    change_per_week: float
    dropped: list[PlayerRef]  # who this team would have to drop to fit its roster
    lineup_before: list[LineupSlot]
    lineup_after: list[LineupSlot]


class TradeEvaluationOut(Schema):
    league_id: int
    horizon_weeks: list[int]
    a: TradeSideOut
    b: TradeSideOut


class TradeIdeaOut(Schema):
    other_team_id: int
    other_team_name: str
    gives: list[PlayerRef]  # mine
    gets: list[PlayerRef]  # theirs
    my_change_per_week: float
    their_change_per_week: float


class TradeSuggestionsOut(Schema):
    league_id: int
    max_loss_per_week: float
    ideas: list[TradeIdeaOut]
    ready: bool


# --------------------------------------------------------------------------- P6: Home
class HomeOdds(Schema):
    """The saved playoff and title odds for my team (P5, ADR-178)."""

    playoffs: float | None  # 0..1; None with a `reason`
    title: float | None
    in_playoffs: bool  # the league's playoffs have started: title odds lead
    result: Literal["champion", "knocked", "missed"] | None  # out of it for good
    out_round: int | None  # the playoff round he was knocked out in
    reason: str | None  # why there are no odds for this league
    off_season: bool  # no odds to expect: the result, else the record


class HomeGauges(Schema):
    """The three gauges (ADR-120, ADR-121)."""

    lineup_best: int | None  # starting slots already at their best; None: no lineup this week
    lineup_slots: int
    strength_rank: int | None  # 1 = best lineup for the rest of the season; None until projected
    teams: int
    wins: int
    losses: int
    ties: int
    place: int  # standing: wins (a tie is half), then points for
    playoff_teams: int | None  # how many teams make the playoffs; None: unknown
    odds: HomeOdds | None  # None: not worked out yet


class HomeNewsItem(Schema):
    player: PlayerRef
    headline: str
    published: datetime


class HomeRecap(Schema):
    """Last week (ADR-122): the result and the best call, else the top scorer."""

    week: int
    my_score: float
    opponent_score: float
    result: Literal["won", "lost", "tied"]
    call_started: PlayerRef | None  # started over `call_over` and outscored him by `call_gain`
    call_over: PlayerRef | None
    call_gain: float | None
    top_player: PlayerRef | None
    top_points: float | None


class HomeLeague(Schema):
    league_id: int
    name: str
    week: int | None
    # Why the league shows nothing: credentials_expired, espn_disconnected, not_synced or
    # team_not_chosen.
    problem: str | None = None
    problem_detail: str | None = None  # the readable message for `problem`
    gauges: HomeGauges | None = None
    swaps: list[SwapOut] = []
    questionable: list[QuestionablePlanOut] = []
    waiver: WaiverPlayer | None = None  # only when it adds at least 1 point a week
    trade: TradeIdeaOut | None = None  # only when it adds at least 1 point a week (ADR-122)
    news: list[HomeNewsItem] = []  # this week's notes on the manager's players, newest first
    recap: HomeRecap | None = None
    due_today: bool = False  # a swap or a questionable player's call is due later today


class HomeOut(Schema):
    """Home across every league (ADR-118 to ADR-122)."""

    recap_day: bool  # Monday or Tuesday (Eastern): last week and Improve your team go first
    leagues: list[HomeLeague]
