"""Projections for weeks the app missed, filled in afterwards (ADR-087, ADR-159).

A league that connects in week 10 gets weeks 1 to 9, so its Accuracy screen has a record. Nothing
is trained here: each week is projected by the newest stored training that had only seen games
before it, and the feature table never looks at a game's kickoff or later. Training does not
depend on a league, only the last step (stats to points) does. The Tuesday retrain stores the
trainings as the season goes; `python -m app.scripts.trainings past-weeks` makes any that are
missing.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import League, ModelTraining, NflGame, Player, Projection
from app.logging import get_logger
from app.model.distribution import apply_range, load_ranges
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.project import project
from app.model.ml.team import TEAM_POSITIONS, project_team, team_training_table
from app.model.ml.train import METHOD_VERSION, ModelSet, training_table
from app.model.ml.walk_forward import RETRAIN_WEEKS
from app.model.scoring import scoring_key
from app.services.grading import grade_finished
from app.services.trainings import latest_week_played, models_of, train_through

log = get_logger("past_weeks")
BATCH = 1000
# Trainings a past week may use: the ones the gate made live (kept as "retired" once replaced)
# and the ones made for this. Never a candidate or one the gate rejected.
USABLE = ("live", "retired", "past_weeks")


async def weeks_to_fill(db: AsyncSession, league: League) -> dict[int, int]:
    """Finished weeks this league's scoring has no projections for -> the training to use. Weeks
    with no usable training are left out: nothing can fill them yet."""
    season = league.season
    finished = set(
        await db.scalars(
            select(NflGame.week)
            .where(NflGame.season == season)
            .group_by(NflGame.week)
            .having(func.count(NflGame.home_score) == func.count())
        )
    )
    have = set(
        await db.scalars(
            select(Projection.week)
            .where(
                Projection.season == season,
                Projection.scoring_key == (league.scoring_key or scoring_key(league.scoring_rules)),
                Projection.model_version == METHOD_VERSION,
            )
            .distinct()
        )
    )
    missing = sorted(finished - have)
    if not missing:
        return {}
    played = await latest_week_played(db, season)
    trainings = (
        await db.execute(
            select(ModelTraining.id, ModelTraining.data_season, ModelTraining.data_week)
            .where(ModelTraining.method_version == METHOD_VERSION, ModelTraining.status.in_(USABLE))
            .order_by(ModelTraining.data_season, ModelTraining.data_week, ModelTraining.id)
        )
    ).all()
    out = {}
    for week in missing:
        before = [t.id for t in trainings if (t.data_season, t.data_week) < (season, week)]
        if before and week <= played:
            out[week] = before[-1]
    return out


async def fill_in(db: AsyncSession, league: League) -> dict[str, Any]:
    """Project, store and grade every week `weeks_to_fill` names. Safe to run twice."""
    todo = await weeks_to_fill(db, league)
    if not todo:
        return {"weeks": [], "rows": 0}
    weeks_of: dict[int, list[int]] = defaultdict(list)
    for week, training_id in todo.items():
        weeks_of[training_id].append(week)
    data = await load_model_data(db, [league.season - 1, league.season])
    blocks = []
    for training_id, weeks in weeks_of.items():
        training = await db.get(ModelTraining, training_id)
        assert training is not None
        blocks.append((models_of(training), weeks))
    frame = await asyncio.to_thread(
        project_weeks, data, league.season, blocks, league.scoring_rules
    )
    if frame.empty:
        log.warning("past_weeks_nothing_to_fill", league_id=league.id, weeks=sorted(todo))
        return {"weeks": [], "rows": 0}
    key = league.scoring_key or scoring_key(league.scoring_rules)
    stored = await store_rows(db, frame, league.season, key, league.scoring_rules)
    await db.commit()
    graded = await grade_finished(db, league.season)
    log.info("past_weeks_filled", league_id=league.id, weeks=sorted(todo), rows=stored)
    return {"weeks": sorted(todo), "rows": stored, "graded": graded}


def project_weeks(
    data: ModelData,
    season: int,
    blocks: list[tuple[ModelSet, list[int]]],
    rules: Mapping[str, float],
) -> pd.DataFrame:
    """Every player-game of the given weeks, each block of weeks by its own models."""
    skill = training_table(data, [season]).features
    team = [team_training_table(data, [season], p).features for p in TEAM_POSITIONS]
    keys = ["gsis_id", "week", "position"]
    parts = []
    for models, weeks in blocks:
        rows = skill[skill["week"].isin(weeks)]
        if not rows.empty:
            out = project(models, rows, rules)
            parts.append(
                rows[keys].assign(
                    proj=out["points"].to_numpy(),
                    p_play=out["p_play"].to_numpy(),
                    expected=out["expected"].to_numpy(),
                )
            )
        for table in team:
            rows = table[table["week"].isin(weeks)]
            if not rows.empty:
                points = project_team(models, rows, rules)["points"].to_numpy()
                parts.append(rows[keys].assign(proj=points, p_play=1.0, expected=points))
    if not parts:  # no player-games for these weeks yet (stats only partly loaded)
        return pd.DataFrame(columns=[*keys, "proj", "p_play", "expected"])
    return pd.concat(parts, ignore_index=True)


async def store_rows(
    db: AsyncSession, frame: pd.DataFrame, season: int, key: str, rules: Mapping[str, float]
) -> int:
    """Store projections made afterwards as frozen `backtest` rows (columns gsis_id, week,
    position, proj, p_play, expected). Existing rows are never touched. The caller commits."""
    now = datetime.now(UTC)
    ids = dict(
        (await db.execute(select(Player.gsis_id, Player.id).where(Player.gsis_id.is_not(None))))
        .tuples()
        .all()
    )
    ranges = load_ranges(METHOD_VERSION).for_rules(rules)
    rows = []
    for r in frame[frame["gsis_id"].isin(ids.keys())].to_dict("records"):
        p10, p50, p90 = apply_range(float(r["proj"]), str(r["position"]), ranges)
        rows.append(
            {
                "player_id": ids[r["gsis_id"]],
                "season": season,
                "week": int(r["week"]),
                "scoring_key": key,
                "points": float(r["proj"]),
                "p10": p10,
                "p50": p50,
                "p90": p90,
                "factors": [],
                "model_version": METHOD_VERSION,
                "computed_at": now,
                "frozen": True,
                "p_play": float(r["p_play"]),
                "expected": float(r["expected"]),
                "source": "backtest",
            }
        )
    for i in range(0, len(rows), BATCH):
        await db.execute(insert(Projection).values(rows[i : i + BATCH]).on_conflict_do_nothing())
    return len(rows)


async def train_for_past_weeks(db: AsyncSession, season: int) -> list[ModelTraining]:
    """Make the season's missing trainings: one before weeks 1, 5, 9 and 13, as the model was
    tested (ADR-065), each stopping at the week before."""
    played = await latest_week_played(db, season)
    made = []
    for start in RETRAIN_WEEKS:
        have = await db.scalar(
            select(ModelTraining.id)
            .where(
                ModelTraining.method_version == METHOD_VERSION,
                ModelTraining.data_season == season,
                ModelTraining.data_week == start - 1,
                ModelTraining.status.in_(USABLE),
            )
            .limit(1)
        )
        if start <= played and have is None:
            made.append(await train_through(db, season, start - 1, status="past_weeks"))
    return made
