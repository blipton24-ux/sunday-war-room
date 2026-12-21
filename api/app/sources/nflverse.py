"""The ONLY module that reads nflverse (via nflreadpy). Everything else gets clean frames.

Schema contracts: each loader checks the columns Sunday War Room depends on and raises
`NflverseSchemaError` if one is missing (fail loudly). It never falls back to another season.
Legitimately missing values (a player with no snaps) stay null (fail softly).

Outputs are polars DataFrames with Sunday War Room column names and canonical team codes.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import nflreadpy as nfl
import polars as pl

from app.logging import get_logger
from app.nfl_teams import canonical_team, defense_key

log = get_logger("nflverse")

FANTASY_POSITIONS = ("QB", "RB", "WR", "TE", "K")

# Columns the scoring map (app/model/scoring.py) and the model read. Contract for load_player_stats.
PLAYER_STAT_COLUMNS: tuple[str, ...] = (
    "completions", "attempts", "passing_yards", "passing_tds", "passing_interceptions",
    "passing_air_yards", "receiving_air_yards",
    "sacks_suffered", "sack_fumbles_lost", "passing_2pt_conversions", "passing_first_downs",
    "carries", "rushing_yards", "rushing_tds", "rushing_fumbles_lost", "rushing_first_downs",
    "rushing_2pt_conversions",
    "receptions", "targets", "receiving_yards", "receiving_tds", "receiving_fumbles_lost",
    "receiving_first_downs", "receiving_2pt_conversions",
    "special_teams_tds", "fumble_recovery_tds", "fumbles_total", "fumbles_lost_total",
    "punt_return_yards", "kickoff_return_yards",
    "fg_made", "fg_att", "fg_missed",
    "fg_made_0_19", "fg_made_20_29", "fg_made_30_39", "fg_made_40_49", "fg_made_50_59",
    "fg_made_60_", "fg_missed_0_19", "fg_missed_20_29", "fg_missed_30_39", "fg_missed_40_49",
    "fg_missed_50_59", "fg_missed_60_", "pat_made", "pat_att", "pat_missed",
)  # fmt: skip
PLAYER_KEY_COLUMNS = ("player_id", "player_display_name", "position", "season", "week",
                      "season_type", "team", "opponent_team")  # fmt: skip

TEAM_DEF_COLUMNS: tuple[str, ...] = (
    "def_sacks", "def_interceptions", "fumble_recovery_opp", "def_fumbles_forced", "def_tds",
    "def_safeties", "def_fg_blocks", "def_punt_blocks", "def_pat_blocks", "special_teams_tds",
    "fumble_recovery_tds",
)  # fmt: skip
TEAM_KEY_COLUMNS = ("team", "opponent_team", "season", "week", "season_type")

SCHEDULE_COLUMNS = ("game_id", "season", "game_type", "week", "gameday", "gametime",
                    "home_team", "away_team", "home_score", "away_score", "spread_line",
                    "total_line", "roof")  # fmt: skip
SNAP_COLUMNS = ("pfr_player_id", "season", "week", "game_type", "offense_pct")
ROSTER_COLUMNS = ("season", "week", "game_type", "gsis_id", "status")
BACKGROUND_COLUMNS = ("gsis_id", "birth_date", "rookie_season", "draft_year", "draft_round",
                      "draft_pick")  # fmt: skip
INJURY_COLUMNS = ("season", "game_type", "week", "gsis_id", "report_status", "practice_status",
                  "report_primary_injury")  # fmt: skip
# Up to 2024 the injury file has one row per practice day, ordered by `date_modified`; from 2025
# it has one row per player-week and no `date_modified` column.
INJURY_ORDER_COLUMN = "date_modified"
ID_COLUMNS = ("gsis_id", "sleeper_id", "espn_id", "yahoo_id", "pfr_id", "name", "position")
PLAYER_LIST_COLUMNS = ("gsis_id", "display_name", "position", "latest_team", "espn_id")


class NflverseSchemaError(RuntimeError):
    """An nflverse file no longer has a column we depend on."""


def current_season() -> int:
    """The NFL season nflverse considers current (rolls over in the spring)."""
    return int(nfl.get_current_season())


def check_columns(df: pl.DataFrame, required: Iterable[str], what: str) -> None:
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise NflverseSchemaError(f"nflverse {what} is missing columns: {missing}")


def _check_seasons(df: pl.DataFrame, seasons: Sequence[int], what: str) -> None:
    """Every requested season must be present: never silently train on fewer seasons."""
    got = set(df["season"].unique().to_list()) if df.height else set()
    absent = sorted(set(seasons) - got)
    if absent:
        raise NflverseSchemaError(f"nflverse {what} has no rows for seasons {absent}")


def _canon(col: str) -> pl.Expr:
    return pl.col(col).map_elements(canonical_team, return_dtype=pl.String)


# --------------------------------------------------------------------------- weekly stats
def load_player_stats(seasons: Sequence[int]) -> pl.DataFrame:
    """Regular-season weekly offense + kicker stats, one row per player-week."""
    raw = nfl.load_player_stats(list(seasons))
    check_columns(raw, PLAYER_KEY_COLUMNS + PLAYER_STAT_COLUMNS, "player_stats")
    _check_seasons(raw, seasons, "player_stats")
    df = raw.filter(
        (pl.col("season_type") == "REG")
        & pl.col("player_id").is_not_null()
        & (
            pl.col("position").is_in([*FANTASY_POSITIONS, "FB"])
            # A two-way player such as Travis Hunter (a cornerback here, a receiver in fantasy)
            # counts in the games he was used on offense (M-44).
            | (pl.sum_horizontal(pl.col("targets", "carries", "attempts").fill_null(0)) > 0)
        )
    )
    return df.select(
        pl.col("player_id").alias("gsis_id"),
        pl.col("player_display_name").alias("name"),
        "position",
        "season",
        "week",
        "season_type",
        _canon("team").alias("team"),
        _canon("opponent_team").alias("opponent"),
        *[pl.col(c).cast(pl.Float64).fill_null(0.0) for c in PLAYER_STAT_COLUMNS],
    )


def load_defense_stats(seasons: Sequence[int], schedule: pl.DataFrame) -> pl.DataFrame:
    """Team-defense weekly rows, shaped like player rows (gsis_id = TEAM_<abbr>, position DEF).

    `points_allowed` comes from the final score in the schedule.
    """
    raw = nfl.load_team_stats(list(seasons))
    check_columns(raw, TEAM_KEY_COLUMNS + TEAM_DEF_COLUMNS, "team_stats")
    _check_seasons(raw, seasons, "team_stats")
    df = raw.filter(pl.col("season_type") == "REG").select(
        "season",
        "week",
        _canon("team").alias("team"),
        _canon("opponent_team").alias("opponent"),
        *[pl.col(c).cast(pl.Float64).fill_null(0.0) for c in TEAM_DEF_COLUMNS],
    )
    allowed = pl.concat(
        [
            schedule.select(
                "season", "week", pl.col("home").alias("team"),
                pl.col("away_score").cast(pl.Float64).alias("points_allowed"),
            ),
            schedule.select(
                "season", "week", pl.col("away").alias("team"),
                pl.col("home_score").cast(pl.Float64).alias("points_allowed"),
            ),
        ]
    )  # fmt: skip
    df = df.join(allowed, on=["season", "week", "team"], how="left")
    return df.with_columns(
        pl.col("team").map_elements(defense_key, return_dtype=pl.String).alias("gsis_id"),
        pl.lit("DEF").alias("position"),
        pl.col("team").alias("name"),
        pl.lit("REG").alias("season_type"),
    )


# --------------------------------------------------------------------------- schedule
def load_schedule(seasons: Sequence[int]) -> pl.DataFrame:
    """Regular-season games with kickoff as UTC (nflverse times are US/Eastern)."""
    raw = nfl.load_schedules(list(seasons))
    check_columns(raw, SCHEDULE_COLUMNS, "schedules")
    _check_seasons(raw, seasons, "schedules")
    return raw.filter(pl.col("game_type") == "REG").select(
        "game_id",
        "season",
        "week",
        pl.col("game_type"),
        _canon("home_team").alias("home"),
        _canon("away_team").alias("away"),
        (pl.col("gameday") + " " + pl.col("gametime"))
        .str.strptime(pl.Datetime("us"), "%Y-%m-%d %H:%M", strict=False)
        .dt.replace_time_zone("America/New_York")
        .dt.convert_time_zone("UTC")
        .alias("kickoff_at"),
        pl.col("home_score").cast(pl.Int32),
        pl.col("away_score").cast(pl.Int32),
        pl.col("spread_line").cast(pl.Float64),
        pl.col("total_line").cast(pl.Float64),
        pl.col("roof").cast(pl.String),
    )


def download_players() -> pl.DataFrame:
    """nflverse's full player list, raw (one download feeds background and the player list)."""
    return nfl.load_players()


def load_player_background(raw: pl.DataFrame | None = None) -> pl.DataFrame:
    """Birth date, rookie season and draft year, round and pick for every player nflverse knows
    (retired ones included), one row per gsis_id. Empty draft columns mean undrafted.
    `raw` is nflverse's player list when the caller already downloaded it."""
    raw = nfl.load_players() if raw is None else raw
    check_columns(raw, BACKGROUND_COLUMNS, "players")
    return (
        raw.filter(pl.col("gsis_id").is_not_null())
        .select(
            pl.col("gsis_id").cast(pl.String),
            pl.col("birth_date").cast(pl.String).str.to_date("%Y-%m-%d", strict=False),
            *(pl.col(c).cast(pl.Int64) for c in BACKGROUND_COLUMNS[2:]),
        )
        .unique(subset=["gsis_id"], keep="first")
    )


def load_player_list(raw: pl.DataFrame | None = None) -> pl.DataFrame:
    """Every player nflverse knows with an NFL id: gsis_id, name, position, team, espn_id.

    Rookies reach this list weeks before the id crosswalk (`load_id_crosswalk`) lists their
    Sleeper id, so it is the second way to link a player (backlog M-13). An espn_id on more than
    one row is blanked, never guessed.
    """
    raw = nfl.load_players() if raw is None else raw
    check_columns(raw, PLAYER_LIST_COLUMNS, "players")
    df = (
        raw.filter(pl.col("gsis_id").is_not_null())
        .select(
            pl.col("gsis_id").cast(pl.String),
            pl.col("display_name").cast(pl.String).alias("name"),
            pl.col("position").cast(pl.String),
            pl.col("latest_team").cast(pl.String).alias("team"),
            pl.col("espn_id").cast(pl.String),
        )
        .unique(subset=["gsis_id"], keep="first")
    )
    shared = df.filter(pl.col("espn_id").is_not_null()).group_by("espn_id").len()
    shared = shared.filter(pl.col("len") > 1)["espn_id"]
    return df.with_columns(
        pl.when(pl.col("espn_id").is_in(shared.implode()))
        .then(None)
        .otherwise(pl.col("espn_id"))
        .alias("espn_id")
    )


DEPTH_POSITIONS = ("QB", "RB", "WR", "TE")
DEPTH_TIERS = 3  # starter, next in line, deeper
WR_TIER_LIMITS = (3, 5)  # 2025+ format: WR1-3 are starters, WR4-5 next in line


def _tier(position: pl.Expr, rank: pl.Expr) -> pl.Expr:
    """Depth tier 1-3 from a straight-down rank (2025+ format)."""
    wr = (
        pl.when(rank <= WR_TIER_LIMITS[0])
        .then(1)
        .when(rank <= WR_TIER_LIMITS[1])
        .then(2)
        .otherwise(3)
    )
    return pl.when(position == "WR").then(wr).otherwise(pl.min_horizontal(rank, DEPTH_TIERS))


def load_depth_tiers(seasons: Sequence[int]) -> pl.DataFrame:
    """Each offensive player's depth-chart tier the week of each game: 1 starter,
    2 next in line, 3 deeper. One row per player-week: gsis_id, season, week, depth_tier.

    Up to 2024 nflverse publishes a chart per week, where several receivers share level 1 (one
    per formation slot): the tier is that level. From 2025 it publishes dated snapshots that
    number players straight down; a week uses the last snapshot taken before the day of its
    first kickoff, so nothing from game day or later is read.
    """
    frames = []
    weekly = [s for s in seasons if s <= 2024]
    if weekly:
        raw = nfl.load_depth_charts(weekly)
        check_columns(
            raw, ("season", "week", "game_type", "gsis_id", "depth_team", "depth_position",
                  "formation"), "depth_charts",
        )  # fmt: skip
        frames.append(
            raw.filter(
                (pl.col("game_type") == "REG")
                & (pl.col("formation") == "Offense")
                & pl.col("gsis_id").is_not_null()
                & pl.col("depth_position").is_in(DEPTH_POSITIONS)
            )
            .group_by(["gsis_id", "season", "week"])
            .agg(pl.col("depth_team").cast(pl.Int64, strict=False).min().alias("depth_tier"))
            .with_columns(pl.min_horizontal("depth_tier", DEPTH_TIERS).alias("depth_tier"))
            .select(
                "gsis_id",
                pl.col("season").cast(pl.Int64),
                pl.col("week").cast(pl.Int64),
                pl.col("depth_tier").cast(pl.Int64),
            )
        )
    snapshots = [s for s in seasons if s >= 2025]
    if snapshots:
        games = nfl.load_schedules(snapshots).filter(pl.col("game_type") == "REG")
        first_day = games.group_by(["season", "week"]).agg(pl.col("gameday").min())
    for season in snapshots:
        raw = nfl.load_depth_charts([season])
        check_columns(raw, ("dt", "gsis_id", "pos_abb", "pos_rank"), "depth_charts")
        charts = raw.filter(
            pl.col("gsis_id").is_not_null() & pl.col("pos_abb").is_in(DEPTH_POSITIONS)
        )
        stamps = charts.select("dt").unique().sort("dt")["dt"].to_list()
        days = first_day.filter(pl.col("season") == season).sort("week").rows(named=True)
        pick = []
        for day in days:
            before = [d for d in stamps if d < str(day["gameday"])]
            if before:
                pick.append({"week": int(day["week"]), "dt": before[-1]})
        if not pick:
            continue
        chosen = charts.join(pl.DataFrame(pick), on="dt")
        frames.append(
            chosen.group_by(["gsis_id", "week", "pos_abb"])
            .agg(pl.col("pos_rank").min())
            .with_columns(_tier(pl.col("pos_abb"), pl.col("pos_rank")).alias("depth_tier"))
            .group_by(["gsis_id", "week"])
            .agg(pl.col("depth_tier").min())
            .select(
                "gsis_id",
                pl.lit(season, pl.Int64).alias("season"),
                pl.col("week").cast(pl.Int64),
                pl.col("depth_tier").cast(pl.Int64),
            )
        )
    if not frames:
        return pl.DataFrame(
            schema={"gsis_id": pl.String, "season": pl.Int64, "week": pl.Int64,
                    "depth_tier": pl.Int64}
        )  # fmt: skip
    return pl.concat(frames)


# --------------------------------------------------------------------------- snaps + ids
def load_snap_shares(seasons: Sequence[int], ids: pl.DataFrame) -> pl.DataFrame:
    """Offensive snap share per player-week, mapped from PFR ids to gsis ids."""
    raw = nfl.load_snap_counts(list(seasons))
    check_columns(raw, SNAP_COLUMNS, "snap_counts")
    pfr = ids.filter(pl.col("pfr_id").is_not_null()).select("pfr_id", "gsis_id")
    return (
        raw.filter(pl.col("game_type") == "REG")
        .join(pfr, left_on="pfr_player_id", right_on="pfr_id", how="inner")
        .select("gsis_id", "season", "week", pl.col("offense_pct").cast(pl.Float64))
        .unique(subset=["gsis_id", "season", "week"], keep="first")
    )


RED_ZONE = 20  # yards from the opponent's goal line
PBP_COLUMNS = ("season", "season_type", "week", "game_id", "posteam", "fixed_drive", "play_type",
               "yardline_100", "two_point_attempt", "rusher_player_id", "receiver_player_id",
               "air_yards")  # fmt: skip
USAGE_COLUMNS = ("rz_targets", "ez_targets", "rz_carries", "carries_in10", "carries_in5")
# Defense counts the weekly team stats lack (P4 step 12, ADR-078): yards allowed, two-point tries
# returned by the defense, one-point safeties on a try. Since ADR-093 (backlog M-40) also its
# touchdowns by kind (nflverse's `def_tds` leaves out fumble returns), and the points the
# opponent's defense scored against its offense, touchdowns and safeties on runs and passes
# (ESPN leaves those out of points allowed). `pbp_counts` = 1 marks a row that has them: zeros
# are not stored.
DEFENSE_PBP_COLUMNS = ("season", "season_type", "week", "game_id", "home_team", "away_team",
                       "posteam", "defteam", "play_type", "yards_gained", "two_point_attempt",
                       "extra_point_attempt", "safety", "defensive_two_point_conv",
                       "defensive_extra_point_conv", "touchdown", "td_team", "interception",
                       "punt_blocked", "field_goal_result")  # fmt: skip
TD_KINDS = ("int_tds", "fum_ret_tds", "blk_kick_tds", "kr_tds", "pr_tds")
DEFENSE_COUNT_COLUMNS = ("yards_allowed", "two_pt_returns", "one_pt_safeties", *TD_KINDS,
                         "opp_def_tds", "opp_safeties", "pbp_counts")  # fmt: skip
SCRIMMAGE = ("run", "pass", "qb_kneel", "qb_spike")


def _flag(name: str) -> pl.Expr:
    return pl.col(name).fill_null(0).cast(pl.Int64)


def return_touchdowns(raw: pl.DataFrame) -> pl.DataFrame:
    """Touchdowns a team scored without having the ball at the snap: team, season, week, game_id,
    opponent, kind (one of TD_KINDS), and `on_offense`: scored against the opponent's offense (a
    run or pass), not its kicking or return team. On a kickoff nflverse lists the receiving team
    as having the ball; on a punt or field goal, the kicking team."""
    td = raw.filter(
        (pl.col("season_type") == "REG")
        & (pl.col("touchdown").fill_null(0) == 1)
        & pl.col("td_team").is_not_null()
    )
    own = pl.col("td_team") == pl.col("posteam")
    kind = (
        pl.when((pl.col("play_type") == "kickoff") & own).then(pl.lit("kr_tds"))
        .when(pl.col("play_type") == "kickoff").then(pl.lit("fum_ret_tds"))  # kicking team
        .when((pl.col("play_type") == "punt") & ~own & (_flag("punt_blocked") == 1))
        .then(pl.lit("blk_kick_tds"))
        .when((pl.col("play_type") == "punt") & ~own).then(pl.lit("pr_tds"))
        .when(pl.col("play_type") == "punt").then(pl.lit("fum_ret_tds"))  # a muff, recovered
        .when((pl.col("play_type") == "field_goal") & (pl.col("field_goal_result") == "blocked"))
        .then(pl.lit("blk_kick_tds"))
        .when(pl.col("play_type") == "field_goal").then(pl.lit("kr_tds"))  # a missed kick returned
        .when(own).then(None)  # the offense's own touchdown
        .when(_flag("interception") == 1).then(pl.lit("int_tds"))
        .otherwise(pl.lit("fum_ret_tds"))
    )  # fmt: skip
    return (
        td.with_columns(kind.alias("kind"))
        .filter(pl.col("kind").is_not_null())
        .select(
            _canon("td_team").alias("team"),
            pl.col("season").cast(pl.Int64),
            pl.col("week").cast(pl.Int64),
            "game_id",
            pl.when(pl.col("td_team") == pl.col("home_team"))
            .then(_canon("away_team"))
            .otherwise(_canon("home_team"))
            .alias("opponent"),
            "kind",
            pl.col("play_type").is_in(["run", "pass"]).alias("on_offense"),
        )
    )


def defense_counts(raw: pl.DataFrame) -> pl.DataFrame:
    """Per defense per regular-season week, from play-by-play (P4 step 12).

    `yards_allowed`: the offense's net yards against it, every scrimmage play that counted (runs,
    passes with sacks at their loss, kneels, spikes); penalty-wiped plays and tries left out, as
    in a box score's total yards. `two_pt_returns`: tries the defense took back for two points.
    `one_pt_safeties`: safeties on a try, which score one point for the defense. TD_KINDS: its
    touchdowns by kind (`return_touchdowns`); `opp_def_tds` and `opp_safeties`: what the
    opponent's defense scored against its offense on runs and passes (ADR-093)."""
    plays = raw.filter((pl.col("season_type") == "REG") & pl.col("defteam").is_not_null())
    tries = (pl.col("two_point_attempt").fill_null(0) == 1) | (
        pl.col("extra_point_attempt").fill_null(0) == 1
    )
    return (
        plays.group_by(_canon("defteam").alias("team"), "season", "week")
        .agg(
            pl.col("yards_gained")
            .filter(pl.col("play_type").is_in(SCRIMMAGE) & ~tries)
            .fill_null(0)
            .sum()
            .cast(pl.Float64)
            .alias("yards_allowed"),
            (_flag("defensive_two_point_conv") + _flag("defensive_extra_point_conv"))
            .sum()
            .cast(pl.Float64)
            .alias("two_pt_returns"),
            (_flag("safety") * tries.cast(pl.Int64))
            .sum()
            .cast(pl.Float64)
            .alias("one_pt_safeties"),
        )
        .with_columns(pl.col("season").cast(pl.Int64), pl.col("week").cast(pl.Int64))
        .join(_touchdown_counts(raw), on=["team", "season", "week"], how="left")
        .with_columns(
            *(pl.col(c).fill_null(0.0) for c in (*TD_KINDS, "opp_def_tds", "opp_safeties")),
            pl.lit(1.0).alias("pbp_counts"),
        )
        .select("team", "season", "week", *DEFENSE_COUNT_COLUMNS)
    )


def _touchdown_counts(raw: pl.DataFrame) -> pl.DataFrame:
    """Per team-week: its return touchdowns by kind, and what the opponent's defense scored
    against its offense (touchdowns, and safeties outside a try)."""
    tds = return_touchdowns(raw)
    keys = ["team", "season", "week"]
    tries = (_flag("two_point_attempt") == 1) | (_flag("extra_point_attempt") == 1)
    safeties = (
        raw.filter(
            (pl.col("season_type") == "REG") & (_flag("safety") == 1) & ~tries
            & pl.col("play_type").is_in(["run", "pass"]) & pl.col("posteam").is_not_null()
        )
        .group_by(_canon("posteam").alias("team"), pl.col("season").cast(pl.Int64),
                  pl.col("week").cast(pl.Int64))
        .agg(pl.len().cast(pl.Float64).alias("opp_safeties"))
    )  # fmt: skip
    mine = (
        tds.group_by(keys)
        .agg(*((pl.col("kind") == k).sum().cast(pl.Float64).alias(k) for k in TD_KINDS))
    )  # fmt: skip
    theirs = (
        tds.filter(pl.col("on_offense"))
        .group_by(pl.col("opponent").alias("team"), "season", "week")
        .agg(pl.len().cast(pl.Float64).alias("opp_def_tds"))
    )  # fmt: skip
    schema = {"team": pl.String, "season": pl.Int64, "week": pl.Int64}
    if mine.is_empty():
        mine = pl.DataFrame(schema={**schema, **dict.fromkeys(TD_KINDS, pl.Float64)})
    if theirs.is_empty():
        theirs = pl.DataFrame(schema={**schema, "opp_def_tds": pl.Float64})
    if safeties.is_empty():
        safeties = pl.DataFrame(schema={**schema, "opp_safeties": pl.Float64})
    return mine.join(theirs, on=keys, how="full", coalesce=True).join(
        safeties, on=keys, how="full", coalesce=True
    )


def add_defense_counts(defense: pl.DataFrame, counts: pl.DataFrame) -> pl.DataFrame:
    """Team-defense rows with the play-by-play counts joined on (team, season, week)."""
    return defense.join(
        counts.with_columns(pl.col("season").cast(defense.schema["season"]),
                            pl.col("week").cast(defense.schema["week"])),
        on=["team", "season", "week"], how="left",
    )  # fmt: skip


def load_play_usage(
    seasons: Sequence[int],
) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """Goal-line and red-zone usage from play-by-play, counts only (ADR-071).

    Returns (player-week counts, team-week red-zone drives, defense counts: `defense_counts`).
    Regular season only; penalty-wiped
    plays (`no_play`) and two-point tries are left out. A red-zone target is a pass thrown to
    him from the opponent's 20 or closer; an end-zone target is one whose air yards reach the
    goal line; carries inside the 10 and 5 start at that yard line or closer. A team red-zone
    drive has at least one run or pass snapped at the 20 or closer. Read one season at a time:
    a season of plays is about 100 MB in memory, the counts a few hundred KB."""
    players, teams, defenses = [], [], []
    for season in seasons:
        raw = nfl.load_pbp([season])
        check_columns(raw, PBP_COLUMNS + DEFENSE_PBP_COLUMNS, "play_by_play")
        _check_seasons(raw, [season], "play_by_play")
        defenses.append(defense_counts(raw.select(*DEFENSE_PBP_COLUMNS)))
        plays = raw.filter(
            (pl.col("season_type") == "REG")
            & pl.col("play_type").is_in(["run", "pass"])
            & (pl.col("two_point_attempt").fill_null(0) == 0)
            & pl.col("yardline_100").is_not_null()
        ).select(*PBP_COLUMNS)
        yl = pl.col("yardline_100")
        targets = (
            plays.filter(
                (pl.col("play_type") == "pass") & pl.col("receiver_player_id").is_not_null()
            )
            .group_by(pl.col("receiver_player_id").alias("gsis_id"), "season", "week")
            .agg(
                (yl <= RED_ZONE).sum().alias("rz_targets"),
                (pl.col("air_yards") >= yl).fill_null(False).sum().alias("ez_targets"),
            )
        )
        carries = (
            plays.filter((pl.col("play_type") == "run") & pl.col("rusher_player_id").is_not_null())
            .group_by(pl.col("rusher_player_id").alias("gsis_id"), "season", "week")
            .agg(
                (yl <= RED_ZONE).sum().alias("rz_carries"),
                (yl <= 10).sum().alias("carries_in10"),
                (yl <= 5).sum().alias("carries_in5"),
            )
        )
        both = targets.join(carries, on=["gsis_id", "season", "week"], how="full", coalesce=True)
        players.append(
            both.select(
                "gsis_id", pl.col("season").cast(pl.Int64), pl.col("week").cast(pl.Int64),
                *[pl.col(c).fill_null(0).cast(pl.Int64) for c in USAGE_COLUMNS],
            ).filter(pl.sum_horizontal(*USAGE_COLUMNS) > 0)
        )  # fmt: skip
        teams.append(
            plays.filter((yl <= RED_ZONE) & pl.col("posteam").is_not_null())
            .group_by("posteam", "season", "week")
            .agg(pl.struct("game_id", "fixed_drive").n_unique().alias("rz_drives"))
            .select(
                _canon("posteam").alias("team"), pl.col("season").cast(pl.Int64),
                pl.col("week").cast(pl.Int64), pl.col("rz_drives").cast(pl.Int64),
            )
        )  # fmt: skip
    empty_p = pl.DataFrame(schema={"gsis_id": pl.String, "season": pl.Int64, "week": pl.Int64,
                                   **dict.fromkeys(USAGE_COLUMNS, pl.Int64)})  # fmt: skip
    empty_t = pl.DataFrame(schema={"team": pl.String, "season": pl.Int64, "week": pl.Int64,
                                   "rz_drives": pl.Int64})  # fmt: skip
    empty_d = pl.DataFrame(schema={"team": pl.String, "season": pl.Int64, "week": pl.Int64,
                                   **dict.fromkeys(DEFENSE_COUNT_COLUMNS, pl.Float64)})  # fmt: skip
    return (
        pl.concat(players) if players else empty_p,
        pl.concat(teams) if teams else empty_t,
        pl.concat(defenses) if defenses else empty_d,
    )


def load_injury_reports(seasons: Sequence[int]) -> pl.DataFrame:
    """Weekly game-status injury reports, one row per player-week (regular season).

    nflverse lists each practice day as its own row; the game designation (Out, Doubtful,
    Questionable) is the latest one the team filed that week. Players on the report with no
    designation keep a null `report_status`. Players on a reserve list that week (the weekly
    roster status `RES`, which includes injured reserve and is visible the week the placement
    happens, unlike the report) carry `roster_status = "RES"`.
    """
    raw = nfl.load_injuries(list(seasons))
    check_columns(raw, INJURY_COLUMNS, "injuries")
    _check_seasons(raw, seasons, "injuries")
    rows = raw.filter(
        (pl.col("game_type") == "REG") & pl.col("gsis_id").is_not_null()
    ).with_columns(
        pl.col("season").cast(pl.Int64),
        pl.col("week").cast(pl.Int64),  # 2016-2020: decimals
    )
    if INJURY_ORDER_COLUMN in rows.columns:
        rows = rows.sort(INJURY_ORDER_COLUMN, nulls_last=False, maintain_order=True)
    reports = rows.group_by(["gsis_id", "season", "week"], maintain_order=True).agg(
        pl.col("report_status").drop_nulls().last().alias("report_status"),
        pl.col("practice_status").drop_nulls().last().alias("practice_status"),
        pl.col("report_primary_injury").drop_nulls().last().alias("injury"),
    )
    rosters = nfl.load_rosters_weekly(list(seasons))
    check_columns(rosters, ROSTER_COLUMNS, "rosters_weekly")
    _check_seasons(rosters, seasons, "rosters_weekly")
    reserve = (
        rosters.filter(
            (pl.col("game_type") == "REG")
            & pl.col("gsis_id").is_not_null()
            & (pl.col("status") == "RES")
        )
        .select(
            "gsis_id",
            pl.col("season").cast(pl.Int64),
            pl.col("week").cast(pl.Int64),
            pl.lit("RES").alias("roster_status"),
        )
        .unique(subset=["gsis_id", "season", "week"])
    )
    return reports.join(reserve, on=["gsis_id", "season", "week"], how="full", coalesce=True)


def load_id_crosswalk() -> pl.DataFrame:
    """gsis <-> sleeper/espn/yahoo/pfr ids. Ambiguous rows are dropped, never guessed.

    A sleeper_id or gsis_id that appears on more than one row is excluded (logged), because
    linking it to the wrong player would silently project the wrong person.
    """
    raw = nfl.load_ff_playerids()
    check_columns(raw, ID_COLUMNS, "ff_playerids")
    df = raw.select(
        pl.col("gsis_id").cast(pl.String),
        pl.col("sleeper_id").cast(pl.String),
        pl.col("espn_id").cast(pl.String),
        pl.col("yahoo_id").cast(pl.String),
        pl.col("pfr_id").cast(pl.String),
        "name",
        "position",
    ).filter(pl.col("gsis_id").is_not_null())
    before = df.height
    for key in ("gsis_id", "sleeper_id", "pfr_id"):
        dupes = (
            df.filter(pl.col(key).is_not_null()).group_by(key).len().filter(pl.col("len") > 1)[key]
        )
        if dupes.len():
            log.warning("crosswalk_ambiguous_ids", key=key, ids=dupes.to_list()[:20])
            df = df.filter(~pl.col(key).is_in(dupes.implode()) | pl.col(key).is_null())
    log.info("crosswalk_loaded", rows=df.height, dropped=before - df.height)
    return df
