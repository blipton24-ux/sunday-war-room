"""The owner's commands for model trainings (P4 step 10b, ADR-076).

python -m app.scripts.trainings list            # newest trainings, status and gate result
python -m app.scripts.trainings retrain         # train now and run the gate
python -m app.scripts.trainings promote 7       # make training 7 live by hand
"""

from __future__ import annotations

import argparse
import asyncio
import json

from app.db.session import get_engine, get_sessionmaker
from app.services import model_gate


async def _main(args: argparse.Namespace) -> None:
    async with get_sessionmaker()() as db:
        if args.command == "list":
            for t in await model_gate.list_trainings(db):
                reasons = (t.gate or {}).get("reasons") or []
                print(f"{t.id:>4}  {t.method_version}  {t.status:<9}  data {t.data_season} wk "
                      f"{t.data_week:<2}  {t.trained_at:%Y-%m-%d %H:%M}  "
                      f"{'; '.join(reasons) if reasons else ''}")  # fmt: skip
        elif args.command == "retrain":
            print(json.dumps(await model_gate.retrain(db), indent=1))
        else:
            row = await model_gate.promote(db, args.training_id)
            print(f"training {row.id} is live")
    await get_engine().dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("retrain")
    promote = sub.add_parser("promote")
    promote.add_argument("training_id", type=int)
    asyncio.run(_main(parser.parse_args()))


if __name__ == "__main__":
    main()
