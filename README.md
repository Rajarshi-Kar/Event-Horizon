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

API docs at `http://localhost:8000/docs`. Backend tests: `pytest -q` (41 tests, no external services
required — Postgres/Redis are only needed for future background-job/persistence features, not yet
wired into the request path). Default seeded login is `admin` / `admin`.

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
  consensus/    from-scratch Raft implementation + Raft-elected cluster controller
  replication/  leader/follower replication simulation, broker heartbeats
  consumer/     consumer group membership, partition assignment, offset commits
  network/      custom length-prefixed binary TCP protocol + asyncio server/client
  auth/         JWT auth (bcrypt password hashing, HS256 tokens, seeded admin user)
  metrics/      Prometheus counters/gauges incremented on the request path
  broker/       Broker: composes all of the above into one entry point
  api/          FastAPI routers (REST + WebSocket) — the only surface the frontend talks to
frontend/src/
  api/          typed fetch client (attaches JWT bearer token automatically)
  auth/         AuthContext (login/logout, token persisted in localStorage)
  hooks/        useClusterStatsSocket — rolling WebSocket sample buffer for live charts
  components/   Layout (sidebar/topnav), shared UI (StatCard, ...)
  pages/        Dashboard (live Recharts), Topics, Topic Detail, Brokers, Replication
                (Raft node states), Consumer Groups, Message Explorer, Login
```

## Status

This is a learning project built incrementally. Implemented: storage engine with crash recovery,
topic/partition management, a from-scratch Raft consensus module electing the cluster controller,
simulated pull-based replication with ISR tracking and Raft-committed failover, consumer-group
rebalancing, a custom binary TCP protocol for the producer/consumer data path (separate from the
REST management API), JWT authentication, Prometheus metrics wired into the request path, and a
dashboard UI with live WebSocket-driven charts and a login flow. Not yet implemented: Celery
background jobs and Postgres-backed persistence of cluster metadata (currently in-memory —
Postgres/Redis are provisioned in Docker Compose but not yet wired into the request path).
