# api — FastAPI server + ARQ worker

One Python codebase that runs as the API server or the background worker ([ADR-013](../docs/Decisions/ADR-013-Backend-FastAPI.md)).

## Run it in Docker
`docker compose up --build` from the repo root runs everything; the image is `api/Dockerfile` (one image, three jobs:
the API, the worker, the migration). Backend tests inside the locked image:
```bash
docker build --target test -t swr-api-test api
docker compose up -d db redis     # then, on the compose network:
docker run --rm --network sunday-war-room_default -e ENVIRONMENT=test   -e TEST_DATABASE_URL=postgresql+asyncpg://swr:swr@db:5432/swr_test -e REDIS_URL=redis://redis:6379/0 swr-api-test
```

## Game days (running the worker locally, P-27)

Until deploy (P8), the scheduled jobs run only while the stack is up on the owner's laptop, during
game windows. From the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\game-day.ps1 start    # stack up, catch-up, laptop kept awake
powershell -ExecutionPolicy Bypass -File scripts\game-day.ps1 status   # containers, helper, latest job runs
powershell -ExecutionPolicy Bypass -File scripts\game-day.ps1 stop     # stack down, laptop may sleep
```

`start` rebuilds the images (cached, so quick when nothing changed), then runs
`python -m app.scripts.catch_up` in the worker: a sync for every followed league, and the stats
ingest if its 10:00 UTC run was missed (the cron never runs a missed job late; on a Tuesday the
ingest queues the retrain). It keeps the system and screen awake until `stop`, because Modern
Standby pauses Docker once the screen times out; keep the lid open. Windows (Eastern): Thursday
~7 PM to after the night game; Sunday ~10 AM to after Monday's night game; Tuesday morning.

`uv.lock` pins every package ([ADR-039](../docs/Decisions/ADR-039-Python-Dependency-Lock-uv.md)). After editing
`pyproject.toml`, regenerate it (in Linux, so the result doesn't depend on your machine):
```bash
docker run --rm -v "$PWD:/work" -w /work python:3.12-slim-bookworm sh -c "pip install uv==0.13.7 && uv lock"
```
`pip install -e ".[dev]"` (below) still works for local development but does not use the lock.

## Local setup
```bash
# from FFCC/: start Postgres (+pgvector) and Redis
docker compose up -d db redis

# from FFCC/api/
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"      # macOS/Linux: .venv/bin/python
.venv/Scripts/alembic upgrade head                   # build the schema in the dev database
.venv/Scripts/uvicorn app.main:app --reload          # http://localhost:8000/health (docs: /docs)
.venv/Scripts/arq app.worker.WorkerSettings          # the background worker (second terminal)
```

## Layout
| Path | What |
|---|---|
| `app/main.py`, `app/routers/` | HTTP endpoints (thin) |
| `app/auth/` | API token verification, `current_user`, league membership checks |
| `app/adapters/` | `LeagueAdapter` interface + `sleeper.py` (only module that talks to Sleeper) |
| `app/services/` | Orchestration, e.g. `sync.py` (adapter output -> Postgres upserts) |
| `app/jobs/`, `app/worker.py` | ARQ jobs + schedule; `sync_runs` tracking and retry policy |
| `app/db/` | SQLAlchemy models + session; migrations in `alembic/` |
| `app/model/ml/` | P4 machine-learning model: `data.py` (inputs from Postgres), `features.py` (feature table), `targets.py`, `train.py`; `python -m app.scripts.train_ml` trains season by season and writes the ML Training Report |
| `tests/fixtures/sleeper/` | Recorded, anonymized Sleeper responses from a real league |

> **Windows note:** on some CPUs the default Polars build hangs at import, so `pyproject.toml`
> asks Windows for the compatibility build (`polars[rtcompat]`) automatically. Linux (Docker,
> CI, production) gets the standard one.

## Checks
```bash
.venv/Scripts/python -m pytest          # unit + integration (needs db + redis running)
.venv/Scripts/ruff check . && .venv/Scripts/ruff format --check .
.venv/Scripts/mypy app tests
```
Integration tests use the separate `swr_test` database and rebuild it from the
Alembic migrations on every run, so the migrations are exercised too.

## Model work in Linux (the `ml` service)
Windows Smart App Control can block XGBoost's library (`WinError 4551: An Application Control
policy has blocked this file`); when it does, anything that trains or loads the model fails on
Windows. The `ml` service runs the same code in Linux, with the live code mounted (no rebuild per
edit) and run caches in the git-ignored `api/.ml-runs/` (`/runs` inside):
```bash
docker compose --profile tools build ml                      # after pyproject.toml or uv.lock change
docker compose --profile tools run --rm ml pytest -q tests/unit
docker compose --profile tools run --rm ml pytest -q tests/integration   # swr_test on `db`
MSYS_NO_PATHCONV=1 docker compose --profile tools run --rm ml \
  python -m app.scripts.evaluate_ml --cache /runs/x.pkl --report /runs/x.md
MSYS_NO_PATHCONV=1 docker compose --profile tools run --rm ml \
  python -m app.scripts.compare_ml_runs --base /runs/a.pkl --cand /runs/b.pkl
```
Model trainings (P4 step 10, ADR-073/076): the worker retrains every Tuesday after the stats load
and a gate decides whether the new training goes live. The owner's commands:
```bash
docker compose --profile tools run --rm ml python -m app.scripts.trainings list
docker compose --profile tools run --rm ml python -m app.scripts.trainings retrain
docker compose --profile tools run --rm ml python -m app.scripts.trainings promote 7
# once a season, and after a new model version: the models that fill in past weeks (ADR-159)
docker compose --profile tools run --rm ml python -m app.scripts.trainings past-weeks
```
A failed training is emailed when `RESEND_API_KEY` and `OWNER_ALERT_EMAIL` are set (never commit
them), otherwise logged.

`MSYS_NO_PATHCONV=1` stops Git Bash from rewriting `/runs/...` into a Windows path. The service
sets `OMP_NUM_THREADS=8`: with all 16 of the VM's shared CPUs, XGBoost's threads fight and a
realistic model took 40 s instead of 1.2 s. A four-season evaluation takes over an hour; keep
the machine plugged in and awake.

## API contract
`api/openapi.json` is committed and is what the web app's TypeScript client is generated from.
After changing any route, request or response model:
```bash
.venv/Scripts/python -m app.scripts.export_openapi     # rewrite api/openapi.json
cd ../web && npm run generate:api                      # regenerate src/lib/api/schema.d.ts
```
`tests/unit/test_openapi_contract.py` fails if the file is stale, and also checks that every
error response is declared with the one `{detail, code}` shape the API really returns.

## Schema changes
Edit `app/db/models.py`, then:
```bash
.venv/Scripts/alembic revision --autogenerate -m "what changed"
.venv/Scripts/alembic upgrade head
```
`tests/integration/test_schema.py` fails if models and migrations disagree.
