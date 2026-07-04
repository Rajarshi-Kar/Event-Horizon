# EventHorizon

A production-inspired, solo-engineer-feasible reimplementation of the core ideas behind Apache
Kafka: an append-only replicated commit log, partitioned topics, consumer groups, and a
Grafana/Linear-style operations dashboard.

See [claude.md](claude.md) for the project brief, [design.md](design.md) for UI/UX guidelines,
[tech_stack.md](tech_stack.md) for the stack, and [docs/architecture.md](docs/architecture.md) for
how the system is put together.

## Running locally

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs at `http://localhost:8000/docs`. Backend tests: `pytest -q` (20 tests, no external
services required — Postgres/Redis are only needed for auth/background-job features, not yet
wired into the request path).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dev server at `http://localhost:5173`, proxying `/api` and `/ws` to the backend on port 8000.
Frontend tests: `npm run test`.

### Full stack via Docker Compose

```bash
docker compose up --build
```

## Project layout

```
backend/app/
  storage/      append-only log segments, sparse offset index, binary record format
  partition/    per-partition metadata (leader, replicas, ISR)
  topic/        topic creation and partition assignment
  replication/  leader/follower replication simulation, broker heartbeats
  consumer/     consumer group membership, partition assignment, offset commits
  broker/       Broker: composes all of the above into one entry point
  api/          FastAPI routers (REST + WebSocket) — the only surface the frontend talks to
frontend/src/
  api/          typed fetch client
  components/   Layout (sidebar/topnav), shared UI (StatCard, ...)
  pages/        Dashboard, Topics, Topic Detail, Brokers, Consumer Groups, Message Explorer
```

## Status

This is a learning project built incrementally. Implemented: storage engine with crash recovery,
topic/partition management, simulated pull-based replication with ISR tracking, consumer-group
rebalancing, a full REST + WebSocket API, and a dashboard UI covering the primary pages from
`design.md`. Not yet implemented: real Raft-based controller election (leader election here is a
simplified deterministic ISR pick), JWT auth wiring, Celery background jobs, and Postgres-backed
persistence of cluster metadata (currently in-memory).
