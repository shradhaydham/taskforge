# TaskForge

Durable background job processing prototype built with FastAPI and SQLite. Independent AI-assisted personal portfolio project; no employer or client code.

## Architecture

```mermaid
flowchart LR
  Client --> API[FastAPI]
  API --> DB[(SQLite WAL)]
  Worker1[Worker 1] --> DB
  Worker2[Worker 2] --> DB
```

## Quick start

```bash
docker compose up --build
```

Open http://localhost:8000/docs. Submit `POST /jobs` with `{"values":[1,2,3]}` and poll `GET /jobs/{id}` for the result.

For local development with Python 3.12, install `requirements.txt`, run `python -m pytest -q`, then start `uvicorn app:app` and `python app.py` in separate terminals.

## Design decisions

SQLite WAL, transactional claims, expiring worker leases, bounded exponential retries and attempt fencing. This is a single-host prototype, not a Redis/Celery or multi-host deployment. Only a deterministic sum handler is implemented; side effects require idempotency and long-running jobs require lease renewal. No authentication; keep the service local.

## Quality

Pytest API and worker tests, Docker Compose and GitHub Actions configuration. Docker and CI execution require verification.
