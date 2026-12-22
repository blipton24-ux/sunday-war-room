"""Screen endpoints: matchup, lineup, player, accuracy, waivers, trades (docs/Specs/API.md)."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.auth.deps import (
    DB,
    CurrentUser,
    DataMembership,
    Preview,
    get_membership,
    require_league,
)
from app.db.models import League
from app.errors import error_responses
from app.schemas import (
    AccuracyOut,
    HomeOut,
    LineupOut,
    MatchupOut,
    PlayerProjectionOut,
    RankingsOut,
    ScoreboardOut,
    TradeEvaluateIn,
    TradeEvaluationOut,
    TradeRostersOut,
    TradeSuggestionsOut,
    WaiversOut,
)
from app.services import accuracy, home, rankings, trades, views, waivers

router = APIRouter(prefix="/api/v1", tags=["views"], responses=error_responses())
LeagueDep = Annotated[League, Depends(require_league)]
Week = Annotated[int | None, Query(ge=1, le=18, description="Defaults to the current week")]


@router.get("/home", response_model=HomeOut)
async def get_home(user: CurrentUser, db: DB, preview: Preview) -> HomeOut:
    """Home across every league the user follows: gauges, swaps, questionable players, the best
    waiver add and trade idea (1+ point a week), this week's news and last week's recap
    (ADR-118 to ADR-122)."""
    return await home.home_view(db, user, datetime.now(UTC), preview=preview)


@router.get("/leagues/{league_id}/matchup", response_model=MatchupOut)
async def get_matchup(
    league: LeagueDep,
    membership: DataMembership,
    db: DB,
    preview: Preview,
    week: Week = None,
    team_id: Annotated[
        int | None, Query(description="Any team in the league: open its matchup (ADR-132)")
    ] = None,
) -> MatchupOut:
    """Head-to-head: both lineups and benches with projections and ranges, win probability,
    scores. The user's own matchup unless `team_id` names another team in the league."""
    return await views.matchup_view(db, league, membership, week, preview=preview, team_id=team_id)


@router.get("/leagues/{league_id}/scoreboard", response_model=ScoreboardOut)
async def get_scoreboard(
    league: LeagueDep, membership: DataMembership, db: DB, preview: Preview, week: Week = None
) -> ScoreboardOut:
    """Every matchup of the week: scores, projected totals and the win chance (Around the
    league, ADR-132)."""
    return await views.scoreboard_view(db, league, membership, week, preview=preview)


@router.get("/leagues/{league_id}/lineup", response_model=LineupOut)
async def get_lineup(
    league: LeagueDep, membership: DataMembership, db: DB, preview: Preview, week: Week = None
) -> LineupOut:
    """My lineup: current vs optimal, swap suggestions, win chance before/after."""
    return await views.lineup_view(db, league, membership, week, preview=preview)


@router.get("/leagues/{league_id}/accuracy", response_model=AccuracyOut)
async def get_accuracy(league: LeagueDep, membership: DataMembership, db: DB) -> AccuracyOut:
    """How the app's lineup calls did, and how its projections compared with a simple guess, each
    player's own average so far (ADR-160). Only what was known before each game counts."""
    return await accuracy.accuracy_view(db, league, membership)


@router.get("/players/{player_id}/projection", response_model=PlayerProjectionOut)
async def get_player_projection(
    player_id: int,
    user: CurrentUser,
    db: DB,
    preview: Preview,
    league_id: Annotated[int, Query(description="Scores with this league's rules")],
    week: Week = None,
) -> PlayerProjectionOut:
    """One player's projection with every factor, range, and recent games."""
    membership = await get_membership(db, user, league_id)
    league = await db.get(League, membership.league_id)
    assert league is not None
    return await views.player_projection_view(db, league, player_id, week, preview=preview)


@router.get("/leagues/{league_id}/waivers", response_model=WaiversOut)
async def get_waivers(
    league: LeagueDep,
    membership: DataMembership,
    db: DB,
    horizon: Annotated[
        Literal["ros", "week"], Query(description="Rest of season (default) or this week")
    ] = "ros",
) -> WaiversOut:
    """Free agents ranked by points they'd add to my best lineup, with a suggested drop,
    waiver status and (FAAB leagues) a bid guide (ADR-047)."""
    return await waivers.waivers_view(db, league, membership, horizon)


@router.get("/leagues/{league_id}/rankings", response_model=RankingsOut)
async def get_rankings(
    league: LeagueDep,
    membership: DataMembership,
    db: DB,
    horizon: Annotated[
        Literal["ros", "week"], Query(description="Rest of season (default) or this week")
    ] = "ros",
) -> RankingsOut:
    """Every projected player in the league, ranked: rest of season by points per week over
    the last starter at his position (ADR-077), this week by projection; owner tagged."""
    return await rankings.rankings_view(db, league, membership, horizon)


@router.get("/leagues/{league_id}/trades/rosters", response_model=TradeRostersOut)
async def get_trade_rosters(
    league: LeagueDep, membership: DataMembership, db: DB
) -> TradeRostersOut:
    """Every team's roster with rest-of-season points per week, to build a trade from."""
    return await trades.trade_rosters_view(db, league, membership)


@router.post("/leagues/{league_id}/trades/evaluate", response_model=TradeEvaluationOut)
async def evaluate_trade(
    body: TradeEvaluateIn, league: LeagueDep, membership: DataMembership, db: DB
) -> TradeEvaluationOut:
    """Lineup impact of a trade between any two teams in the league (ADR-048)."""
    return await trades.evaluate_trade_view(db, league, body)


@router.get("/leagues/{league_id}/trades/suggestions", response_model=TradeSuggestionsOut)
async def get_trade_suggestions(
    league: LeagueDep,
    membership: DataMembership,
    db: DB,
    max_loss: Annotated[
        float,
        Query(
            ge=0,
            le=trades.MAX_LOSS_CAP,
            description="Most the other team may lose, in points per week",
        ),
    ] = 1.0,
) -> TradeSuggestionsOut:
    """Trades that help my lineup most while the other team loses at most `max_loss`."""
    return await trades.trade_suggestions_view(db, league, membership, max_loss)
