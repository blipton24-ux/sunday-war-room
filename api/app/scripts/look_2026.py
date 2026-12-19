"""The one look at 2026 before shipping model 2.0.0, by backtest (P4 step 11, ADR-087).

    python -m app.scripts.look_2026 --test-cache /runs/ml-eval-adr069.pkl \
        --cache /runs/look-2026.pkl --report /docs/Build-Plan/Ship-Report-2026.md
    python -m app.scripts.look_2026 ... --backfill      # also fill the missed weeks

The model is run walk-forward over the 2026 weeks played so far, exactly as on the four test
seasons (trained on 2016-2025, retrained before weeks 1, 5, 9 and 13 with the 2026 games before
them; the feature table never looks at a game's kickoff or later). The ship rule (ADR-061) is
then read with these weeks as its 2026 condition, in half, full and standard PPR.

`--backfill` stores the same projections for every followed league's scoring, as frozen 2.0.0
rows with `source = "backtest"`, for each 2026 week the app has no frozen 2.0.0 rows for; they
are graded and appear on the Accuracy page labelled as backtest, never on a matchup screen.
Since 2.1.0 (ADR-088) kickers and defenses are projected and backfilled too.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import League, Player, Projection
from app.db.session import get_engine, get_sessionmaker
from app.model import compare
from app.model.distribution import apply_range, load_ranges
from app.model.ml.data import ModelData, load_model_data
from app.model.ml.team import TEAM_POSITIONS, team_training_table
from app.model.ml.train import METHOD_VERSION, training_table
from app.model.ml.walk_forward import ml_walk_forward, team_walk_forward
from app.model.scoring import scoring_key
from app.scripts import backtest
from app.scripts.evaluate_ml import FORMATS, paired_frames
from app.scripts.report_shape import shape_report
from app.services.grading import grade_finished

# The report's Question and "What we did about it" (ADR-094 report template).
QUESTION = (
    "Does the machine-learning model still beat 1.0.0 on the 2026 weeks, the one look "
    "before shipping?"
)
USED_FOR = "The ship call: [ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)."

SEASON = 2026
TEST_SEASONS = (2022, 2023, 2024, 2025)


async def league_rules() -> dict[str, dict[str, float]]:
    """scoring_key -> rules for every league followed this season."""
    async with get_sessionmaker()() as db:
        leagues = (await db.scalars(select(League).where(League.season == SEASON))).all()
        out = {(lg.scoring_key or scoring_key(lg.scoring_rules)): lg.scoring_rules
               for lg in leagues}  # fmt: skip
    await get_engine().dispose()
    return out


def projections_2026(
    first: int, leagues: dict[str, dict[str, float]], cache: Path | None
) -> dict[str, pd.DataFrame]:
    if cache is not None and cache.exists():
        frames: dict[str, pd.DataFrame] = pd.read_pickle(cache).to_dict()
        return frames

    async def _load() -> ModelData:
        async with get_sessionmaker()() as db:
            data = await load_model_data(db, list(range(first, SEASON + 1)))
        await get_engine().dispose()
        return data

    started = time.time()
    data = asyncio.run(_load())
    table = training_table(data, range(first, SEASON + 1))
    formats = {**{f: backtest.SCORING[f] for f in FORMATS}, **leagues}

    def progress(m: str) -> None:
        print(f"{(time.time() - started) / 60:5.1f} min  {m}", file=sys.stderr, flush=True)

    out = ml_walk_forward(table, first, [SEASON], formats, detail=True, progress=progress)
    # kickers and defenses since 2.1.0 (ADR-088): a defense always plays; p_play 1 for kickers too
    # (their injury reports are not used in backtest)
    tables = {p: team_training_table(data, range(first, SEASON + 1), p) for p in TEAM_POSITIONS}
    team = team_walk_forward(tables, first, [SEASON], formats, progress=progress)
    out = {name: pd.concat([frame, team[name].assign(p_play=1.0, expected=team[name]["proj"])],
                           ignore_index=True) for name, frame in out.items()}  # fmt: skip
    if cache is not None:
        pd.Series(out).to_pickle(cache)
    return out


def verdicts(
    test: dict[str, pd.DataFrame], ml: dict[str, pd.DataFrame]
) -> dict[str, tuple[compare.ShipEvidence, compare.Verdict]]:
    out = {}
    for fmt in FORMATS:
        tested = paired_frames(fmt, test[fmt], TEST_SEASONS)
        final = paired_frames(fmt, ml[fmt][["gsis_id", "season", "week", "position", "proj"]],
                              [SEASON])  # fmt: skip
        e = compare.ship_evidence(tested, final)
        out[fmt] = (e, compare.ship_rule(e))
    return out


def render(v: dict[str, tuple[compare.ShipEvidence, compare.Verdict]], weeks: list[int]) -> str:
    lines = [
        "---",
        "title: Ship Report 2026",
        f"date: {datetime.now(UTC).date().isoformat()}",
        "tags: [build-plan, p4, model]",
        "---",
        "",
        "# Ship Report: model 2.0.0, the 2026 look",
        "",
        f"The one look at 2026 ([ADR-087](../Decisions/ADR-087-P4-Ship-By-Backtest.md)): the "
        f"model run walk-forward over 2026 weeks {weeks[0]}-{weeks[-1]}, graded against 1.0.0 on "
        "the same player-games (startable players, injury games left out; negative change is "
        "better). Then ADR-061's ship rule with these weeks as its 2026 condition. Generated by "
        "`python -m app.scripts.look_2026`.",
        "",
        "| Format | 2026 games | 1.0.0 miss | 2.0.0 miss | Change | 95% interval | Ship rule |",
        "|---|---|---|---|---|---|---|",
    ]
    for fmt, (e, verdict) in v.items():
        d = e.final
        assert d is not None
        lines.append(
            f"| {fmt} | {d.n:,} | {d.base_mae:.3f} | {d.cand_mae:.3f} | {d.change:+.3f} | "
            f"{d.low:+.3f} to {d.high:+.3f} | {'passes' if verdict.kept else 'fails'} |"
        )
    for fmt, (_, verdict) in v.items():
        if verdict.reasons:
            lines += ["", f"{fmt} fails on: " + "; ".join(verdict.reasons)]
    lines += ["", "Related: [P4 Build Plan](P4-Build-Plan.md), "
              "[ML Evaluation Report](ML-Evaluation-Report.md)", ""]  # fmt: skip
    return shape_report("\n".join(lines), QUESTION, USED_FOR)


async def backfill(ml: dict[str, pd.DataFrame], leagues: dict[str, dict[str, float]]) -> int:
    """Frozen 2.0.0 backtest rows for each league scoring and week with no frozen 2.0.0 rows."""
    now = datetime.now(UTC)
    stored = 0
    async with get_sessionmaker()() as db:
        ids = dict(
            (await db.execute(select(Player.gsis_id, Player.id).where(Player.gsis_id.is_not(None))))
            .tuples()
            .all()
        )
        for key, rules in leagues.items():
            have = set(
                await db.scalars(
                    select(Projection.week).where(
                        Projection.season == SEASON, Projection.scoring_key == key,
                        Projection.model_version == METHOD_VERSION, Projection.frozen.is_(True),
                    ).distinct()
                )
            )  # fmt: skip
            frame = ml[key][~ml[key]["week"].isin(have) & ml[key]["gsis_id"].isin(ids.keys())]
            ranges = load_ranges(METHOD_VERSION).for_rules(rules)
            rows = []
            for r in frame.to_dict("records"):
                p10, p50, p90 = apply_range(float(r["proj"]), str(r["position"]), ranges)
                rows.append({"player_id": ids[r["gsis_id"]], "season": SEASON,
                             "week": int(r["week"]), "scoring_key": key,
                             "points": float(r["proj"]), "p10": p10, "p50": p50, "p90": p90,
                             "factors": [], "model_version": METHOD_VERSION, "computed_at": now,
                             "frozen": True, "p_play": float(r["p_play"]),
                             "expected": float(r["expected"]), "source": "backtest"})  # fmt: skip
            for i in range(0, len(rows), 1000):
                await db.execute(insert(Projection).values(rows[i : i + 1000])
                                 .on_conflict_do_nothing())  # fmt: skip
            stored += len(rows)
            print(f"{key[:12]}: {len(rows):,} rows, weeks {sorted(set(frame['week']))}",
                  file=sys.stderr)  # fmt: skip
        await db.commit()
        graded = await grade_finished(db, SEASON)
        print(f"graded {graded:,} rows", file=sys.stderr)
    await get_engine().dispose()
    return stored


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=int, default=2016, help="first training season")
    parser.add_argument("--test-cache", type=Path, required=True,
                        help="evaluate_ml's cache of the four test seasons")  # fmt: skip
    parser.add_argument("--cache", type=Path, help="this run's 2026 projections")
    parser.add_argument("--report", type=Path, help="write the Ship Report here")
    parser.add_argument("--backfill", action="store_true", help="store the missed weeks")
    args = parser.parse_args()

    leagues = asyncio.run(league_rules())
    ml = projections_2026(args.first, leagues, args.cache)
    test: dict[str, pd.DataFrame] = pd.read_pickle(args.test_cache).to_dict()
    weeks = sorted(int(w) for w in ml["half"]["week"].unique())
    report = render(verdicts(test, ml), weeks)
    print(report)
    if args.report:
        args.report.write_text(report, encoding="utf-8")
    if args.backfill:
        asyncio.run(backfill(ml, leagues))


if __name__ == "__main__":
    main()
