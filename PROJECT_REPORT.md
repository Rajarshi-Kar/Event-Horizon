# Project Report — EventHorizon

## Batch 2 — 2026-07-05: Raft consensus, auth, custom TCP protocol, live metrics

**Goal of this batch:** substantially raise the technical depth of the project (per user request)
by replacing several "simplified for now" notes from Batch 1 with real implementations, while
keeping everything backward compatible with the existing REST API and dashboard.

### What was added

| Module | Responsibility |
|---|---|
| `app/consensus/raft.py` | From-scratch Raft: randomized election timeouts, `RequestVote` with the log-up-to-date safety check, `AppendEntries` for heartbeats + replication, majority-based commit-index advancement |
| `app/consensus/controller.py` | `ClusterController`: wraps a `RaftCluster`, commits partition-leader reassignments through the Raft log instead of a broker unilaterally picking its successor |
| `app/network/protocol.py` | Length-prefixed binary wire protocol (produce/fetch/ack/error) — the raw data-path protocol, separate from the JSON REST API |
| `app/network/server.py`, `client.py` | `asyncio` TCP server + client implementing the protocol against the shared `Broker` |
| `app/auth/security.py`, `users.py`, `deps.py` | bcrypt password hashing, HS256 JWT issuance/verification, in-memory user store seeded with `admin/admin`, FastAPI auth dependencies |
| `app/api/routes/auth.py` | `POST /api/auth/login` |
| `app/api/routes/cluster.py` | `GET /api/cluster/controller` — exposes live Raft node states for the dashboard |
| `app/metrics/registry.py` | Prometheus counters/gauges (messages produced/consumed, produce latency histogram, ISR size, consumer lag, brokers alive) incremented directly in the request path |
| `app/core/logging.py` | `structlog`-based structured logging configuration |

`POST /api/topics` and `DELETE /api/topics/{name}` now require a valid bearer token
(`get_current_user` dependency). `Broker.check_broker_failures` now routes leader reassignment
through `ClusterController.propose_leader_change` instead of directly mutating partition metadata.

### Frontend additions

- `src/auth/AuthContext.tsx` — token/role state persisted to `localStorage`, `login`/`logout`
- `src/pages/Login.tsx` — login form wired to `/api/auth/login`
- `src/api/client.ts` — automatically attaches the bearer token to every request
- `src/hooks/useClusterStatsSocket.ts` — keeps a rolling 30-sample window from the existing
  `/ws/cluster-stats` feed
- `src/pages/Dashboard.tsx` — replaced static chart placeholders with live Recharts `LineChart`s
  (message count and active-broker count over time) driven by the WebSocket hook
- `src/pages/Replication.tsx` — new page (replacing the earlier placeholder) showing each Raft
  node's state (leader/follower/candidate), term, and which one is the current controller
- Topics page create/delete actions now redirect to `/login` when unauthenticated instead of
  silently failing with a 401

### Tests

Backend test count grew from 20 to **41** (`pytest -q`, all passing):
- `tests/test_raft.py` (6) — single-candidate election, majority requirement, higher-term
  preemption of a stale leader, log replication via `propose`, follower cannot propose, vote denied
  for a stale log
- `tests/test_controller.py` (3) — initial controller election, leader-change proposal updates
  partition metadata, reelection is a no-op when a leader already exists
- `tests/test_protocol.py` (6) — encode/decode round-trips for every frame type including null-key
  and error frames
- `tests/test_network_integration.py` (2, `pytest-asyncio`) — real socket produce→fetch round trip
  over the TCP server/client, and error-frame handling for an unknown partition
- `tests/test_api.py` grew from 5 to 9 tests to cover login success/failure and the
  now-auth-gated topic endpoints

Frontend: still 1 passing unit test plus a clean `npm run build` (bundle grew from ~294 KB to
~641 KB gzip ~191 KB after adding Recharts + auth — noted as a candidate for code-splitting later).

### Verified working end-to-end (manual smoke test)

```
POST /api/auth/login {"username":"admin","password":"admin"}  -> 200, JWT issued
GET  /api/cluster/controller                                   -> {"controller_id":1,"nodes":[...]}
```

Confirmed the Raft cluster elects a controller on broker startup and that the elected node's state
is `LEADER` while the other two are `FOLLOWER`, all at the same term — the expected steady state
after a clean election.

### Known simplifications carried forward

- Raft here is a *from-scratch, in-process* implementation used for controller election over a
  direct-call "transport" (see `RaftCluster`) — it is not driven over real RPC/sockets between
  separate broker processes yet. The custom TCP protocol (`app/network/`) is a separate, working
  piece of real socket infrastructure, but the two aren't wired together yet (Raft nodes don't
  currently exchange `RequestVote`/`AppendEntries` over the TCP layer).
- Cluster metadata (topics, partitions, consumer groups, users) is still in-memory, not persisted
  to Postgres.
- JWT auth currently gates only topic create/delete; produce/consume and consumer-group endpoints
  are still open, matching Kafka's typical model of coarser-grained ACLs but worth tightening later.

### Suggested next batches

1. Have Raft nodes exchange `RequestVote`/`AppendEntries` over the TCP layer instead of direct
   in-process calls, so the consensus module runs across genuinely separate processes.
2. Persist topics/partitions/users to Postgres via SQLAlchemy; use Redis for consumer-group
   coordination state.
3. Extend JWT auth to produce/consume and consumer-group endpoints with role-based scopes.
4. Add Playwright E2E coverage for login → create topic → produce → consume → view lag.
5. Code-split the frontend bundle (Recharts/auth) to bring the initial JS payload back down.

---

## Batch 1 — 2026-07-05: Initial end-to-end build

**Scope:** storage engine through dashboard UI.

### What was built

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

Frontend: Dashboard, Topics, Topic Detail, Brokers, Consumer Groups, Message Explorer pages built
with React 19 + TypeScript + Vite + Tailwind v4, styled per `design.md`.

Infrastructure: Dockerfiles, docker-compose, GitHub Actions CI, `docs/architecture.md`,
`learning_prompt.md`.

20 backend tests + 1 frontend test passing; produce/consume/dashboard endpoints verified live.

## Git / GitHub

Repository pushed to `https://github.com/Rajarshi-Kar/Event-Horizon` on `main`. No collaborators
were added to the repository as part of this work.
