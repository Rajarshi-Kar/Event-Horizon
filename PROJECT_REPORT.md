# Project Report — EventHorizon

**Date:** 2026-07-05
**Scope of this batch:** Initial end-to-end build — storage engine through dashboard UI.

## What was built

### Backend (Python 3.12, FastAPI)

| Module | Responsibility |
|---|---|
| `app/storage/record.py` | Binary record format (offset, timestamp, key, value, CRC32) |
| `app/storage/segment.py` | Append-only `.log` segment + `.index`, mmap reads, crash recovery |
| `app/storage/index.py` | Sparse offset → byte-position index |
| `app/storage/log.py` | `PartitionLog`: multi-segment log, rolling, retention-based deletion |
| `app/partition/` | Partition metadata (leader, replicas, ISR), `PartitionManager` |
| `app/topic/` | `TopicManager`: topic creation, round-robin partition assignment |
| `app/replication/` | Pull-based replication simulation, ISR shrink/expand, heartbeat monitor |
| `app/consumer/` | `ConsumerGroup`: range-assignor partition ownership, rebalancing, offset commits |
| `app/broker/core.py` | `Broker`: composes all subsystems into one entry point |
| `app/api/` | FastAPI routers: topics, produce/consume, consumer-groups, brokers, metrics; WebSocket for live stats |

**Tests:** 20 passing (`pytest -q`) covering record encode/decode + CRC corruption detection,
segment rolling, crash recovery, topic creation/validation, replication/ISR behavior, heartbeat
timeout detection, consumer-group join/leave/rebalance/lag, and full API integration tests
(create topic → produce → consume → consumer-group join → dashboard summary).

### Frontend (React 19, TypeScript, Vite, Tailwind v4)

Pages implemented per `design.md`: Dashboard (cluster stat cards + chart placeholders), Topics
(table + create/delete modal), Topic Detail (per-partition leader/replicas/ISR/HWM), Brokers
(health cards), Consumer Groups (members/assignment/lag), Message Explorer (produce + paginated
consume by offset). Sidebar/top-nav layout and color tokens (`#FAFAF7` background, `#63C5A5` mint
accent, etc.) are wired through a Tailwind v4 `@theme` block matching the design doc's palette.

**Tests:** 1 passing (`npm run test`), plus a clean production build (`npm run build`) with no
TypeScript errors.

### Infrastructure

- `docker-compose.yml`: Postgres, Redis, broker (FastAPI), frontend (Nginx-served static build)
- `backend/Dockerfile`, `frontend/Dockerfile` + `nginx.conf` (reverse-proxies `/api` and `/ws`)
- `.github/workflows/ci.yml`: backend pytest + frontend build/test on push/PR to `main`
- `docs/architecture.md`: layer-by-layer explanation of design choices and their Kafka analogues
- `learning_prompt.md`: a prompt for another LLM to teach this project's concepts interactively

## Verified working end-to-end (manual smoke test)

```
POST /api/topics                                  -> 201, topic created with 2 partitions
POST /api/topics/orders/partitions/0/produce      -> {"partition":0,"offset":0}
GET  /api/topics/orders/partitions/0/consume       -> record round-tripped correctly
GET  /api/dashboard/summary                        -> live counts reflected
```

Frontend built successfully and its dev-server proxy configuration to the backend was verified
by inspection (not yet driven in a live browser session in this batch).

## Known simplifications (by design, for solo-engineer feasibility)

- **No real Raft/controller quorum.** Leader election picks the lowest-numbered remaining ISR
  member deterministically instead of running a full Raft election. This is called out explicitly
  in `docs/architecture.md` and `README.md` so it isn't mistaken for the real thing.
- **Single shared log stands in for per-broker storage.** Since all "brokers" run in one process
  against one `PartitionManager`, replication tracks each follower's *logical* fetch offset rather
  than physically copying bytes into a separate replica log.
- **Cluster metadata (topics, partitions, consumer groups) is in-memory**, not yet persisted to
  Postgres — it resets on broker restart. Postgres/Redis are provisioned in Docker Compose but not
  yet wired into the request path.
- **No JWT auth or Celery jobs wired in yet** — `python-jose`, `passlib`, and `celery` are in
  `requirements.txt` for a future batch but unused today.

## Suggested next batches

1. Persist topic/partition/consumer-group metadata to Postgres via SQLAlchemy; wire Redis for
   consumer-group coordination state.
2. Add JWT-based auth to the API and a login page to the frontend.
3. Replace the in-process replication simulation with real separate broker processes communicating
   over TCP sockets (per `tech_stack.md`'s "Networking" section).
4. Wire the WebSocket `/ws/cluster-stats` feed into live Recharts on the Dashboard page (publish
   rate, replication traffic) instead of the current placeholder panels.
5. Add Playwright E2E coverage for the topic-creation and message-explorer golden paths.

## Git / GitHub

Repository initialized locally and an initial commit was prepared. Pushing to
`https://github.com/Rajarshi-Kar/Event-Horizon` requires the user's GitHub credentials/remote
authorization — see the note in the final assistant message for how to complete this step.
