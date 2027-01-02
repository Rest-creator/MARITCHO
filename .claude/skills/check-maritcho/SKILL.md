---
name: check-maritcho
description: Run Maritcho's checks for the backend, web and database before calling work done. Use before a commit or pull request, or when asked to test, verify or check the project.
---

# Check Maritcho

Report what ran, what failed and what was skipped. A check you didn't run is "not run", never "passes".

## Which checks

| Changed | Run |
| --- | --- |
| `backend/` | Backend, and Database if a model or migration changed |
| `frontend/` | Web, and Browser if a screen or flow changed |
| `mobile/` | `dart format .`, `flutter analyze`, `flutter test`. If Flutter isn't installed, say the change wasn't compiled |
| An API route or its shape | Backend and Web, and update `docs/architecture/openapi.yaml` |

## Backend

The tests need Postgres with pgvector, and Redis. Start throwaway ones on free ports: never the
compose database, and never ports 5432, 6379 or 8000, which other projects on this machine use.

```bash
docker run -d --rm --name maricho-test-db -e POSTGRES_PASSWORD=postgres -p 127.0.0.1:15499:5432 pgvector/pgvector:pg15
docker run -d --rm --name maricho-test-redis -p 127.0.0.1:16399:6379 redis:7-alpine
```

From `backend/`, when `pg_isready` answers:

```bash
export SECRET_KEY=test-secret-key PYTHONPATH=. REDIS_URL=redis://127.0.0.1:16399/0
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:15499/maricho_test
ruff check . && mypy .
ruff format <the files you changed>
pytest --cov
```

Some older files aren't formatted yet, so don't reformat the whole folder inside another change.

The suite takes minutes in one process. To split it, run groups of test files at the same time,
each with its own database name and Redis number. Stop both containers afterwards.

## Database

On an empty database: `alembic upgrade head`, `alembic check`, `alembic downgrade -1`, `alembic upgrade head`.

## Web

From `frontend/`: `npm run typecheck`, `npm run lint`, `npm run test -- --maxWorkers=4`, then `npm run build`.
On a busy machine tests can time out: rerun a failure alone before calling it a bug, and report both runs.
Don't run `typecheck` and `build` together: the build rewrites `.next/types` while it's being read.

## Browser

See `frontend/e2e/`. Look at changed screens at phone width (360 px). The screenshot baselines come
from Docker: run `npm run test:visual:update` only after looking at each difference.

## Two requests at once

Anything that changes money, a booking or a limit needs a test that sends the same request several
times together. See `backend/tests/test_races.py`. Use cases that save a job must read it with
`get_for_update`, or two requests both act on the old status.
