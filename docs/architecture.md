# EventHorizon Architecture

EventHorizon is a learning-oriented reimplementation of the core ideas behind Apache Kafka: an
append-only, partitioned, replicated commit log with consumer-group based parallel consumption.

## Layers (top to bottom)

```
Frontend (React)  --REST + JWT / WebSocket-->  Broker (FastAPI)   --raw TCP-->  Broker (asyncio socket server)
                                                     |
                                                Cluster Controller  -- Raft-elected; commits partition-leader changes
                                                     |
                                                Topic Manager       -- creates topics, assigns partitions to brokers
                                                     |
                                                Partition Manager    -- owns one PartitionLog per (topic, partition)
                                                     |
                                                Storage Engine       -- append-only segments + sparse offset index
                                                     |
                                                Replication Layer    -- leader/follower fetch simulation, ISR tracking
```

### Storage Engine (`app/storage`)

- `record.py` — binary wire format for one record (offset, timestamp, key, value, CRC32). The CRC
  covers everything except the offset field, so a segment can be reindexed without recomputing
  checksums — this matches Kafka's on-disk log format design.
- `segment.py` — a single append-only `.log` file plus its `.index` file. Segments roll over once
  they hit `segment_max_bytes`, and are read via `mmap` for zero-copy scans. On startup, a segment
  replays its own bytes to recover `next_offset` and truncate any partially-written record left by
  a crash.
- `index.py` — a sparse offset index (one entry every N bytes, like Kafka's `index.interval.bytes`)
  so random-offset reads don't need to scan the whole segment from the start.
- `log.py` — `PartitionLog` composes segments into one logical, infinite append-only stream and
  handles segment rolling, retention (deleting whole old segments), and offset-based reads that
  span segment boundaries.

### Partition & Topic layer (`app/partition`, `app/topic`)

- `PartitionMetadata` tracks the replica set, current leader, in-sync replica (ISR) set, and leader
  epoch for one partition.
- `TopicManager` creates topics using round-robin partition assignment (partition N's preferred
  leader is `broker[N % broker_count]`), matching Kafka's default assignor behavior when there's no
  rack awareness configured.

### Consensus (`app/consensus`)

- `raft.py` is a from-scratch implementation of the Raft consensus algorithm — the same algorithm
  KRaft (Kafka's ZooKeeper-replacement controller quorum) is built on. It implements randomized
  election timeouts, the `RequestVote` RPC with Raft's "candidate's log must be at least as
  up-to-date" safety check, and `AppendEntries` used for both heartbeats and log replication with
  majority-based commit-index advancement. `RaftCluster` wires multiple `RaftNode`s together
  in-process (simulating RPC via direct calls) so elections, split votes, term advancement, and log
  replication can all be exercised deterministically in unit tests without flaky timing or sockets.
- `controller.py`'s `ClusterController` wraps a `RaftCluster` and is the one authority allowed to
  reassign a partition's leader: `propose_leader_change` replicates the decision through the Raft
  log (so every controller-eligible node agrees on the same leadership history) before applying it
  to `PartitionMetadata`.

### Replication (`app/replication`)

- `PartitionReplicator` simulates Kafka's pull-based replication: followers advance their fetch
  offset toward the leader's high-water mark. A follower is evicted from the ISR if it falls more
  than `max_lag_records` behind or hasn't been heard from within `max_lag_ms` — mirroring Kafka's
  historical `replica.lag.max.messages` / `replica.lag.time.max.ms` configs.
- `HeartbeatMonitor` tracks per-broker liveness; a broker that misses its heartbeat window is
  considered dead. `Broker.check_broker_failures` then asks the `ClusterController` to reassign
  leadership for any partition that broker led — the ISR-based candidate (see
  `PartitionMetadata.candidate_for_new_leader`) is chosen locally but the assignment itself is
  committed through Raft, not applied unilaterally.

### Consumer groups (`app/consumer`)

- `ConsumerGroup` implements range-assignor style partition ownership: partitions are divided as
  evenly as possible across members. Any join/leave bumps `generation_id` and triggers a rebalance,
  mirroring Kafka's join-group/sync-group generation semantics.
- Committed offsets are tracked per partition so consumer lag (`high_water_mark - committed_offset`)
  can be reported to the dashboard.

### Networking (`app/network`)

- `protocol.py` defines a small length-prefixed binary wire protocol (`[4-byte length][1-byte
  opcode][payload]`) for the raw producer/consumer data path — distinct from the JSON-over-HTTP
  management API, the same way real Kafka clients never speak HTTP to the broker for produce/fetch.
- `server.py` is an `asyncio` TCP server (`BrokerTcpServer`) that dispatches `PRODUCE`/`FETCH`
  frames against the shared `Broker`; `client.py` is a matching asyncio client used both by tests
  and as the basis for a future CLI producer/consumer tool.

### Auth (`app/auth`)

- Passwords are hashed with bcrypt (via passlib); sessions are stateless HS256 JWTs
  (`security.py`). `UserStore` seeds a default `admin/admin` account so the dashboard is usable
  immediately. Topic-mutating endpoints (`POST/DELETE /api/topics`) require a valid bearer token via
  the `get_current_user` FastAPI dependency; a `require_admin` variant exists for admin-only routes.

### Metrics & logging (`app/metrics`, `app/core/logging.py`)

- `app/metrics/registry.py` defines Prometheus counters/gauges/histograms (messages
  produced/consumed, produce latency, ISR size, consumer lag, brokers alive) that are incremented
  directly on the request path in `Broker.produce`/`consume`, not just computed at scrape time —
  so `/metrics` reflects true cumulative totals between scrapes.
- `app/core/logging.py` configures `structlog` for structured (JSON-renderable) log lines with
  consistent key-value fields (e.g. `event=message_produced topic=orders partition=0 offset=42`)
  instead of free-form strings.

### API layer (`app/api`)

FastAPI routers expose auth, topics, produce/consume, consumer-group, broker, cluster/controller,
and metrics endpoints. The API is the *only* way the frontend talks to the broker — it never sees
segment files, mmap buffers, or internal replication bookkeeping. A WebSocket endpoint
(`/ws/cluster-stats`) pushes live cluster stats once a second for the dashboard's real-time charts.

## Why these design choices

- **Append-only segments over a single growing file**: enables O(1) retention (delete whole files)
  and bounds the size of any single mmap.
- **Sparse index over dense index**: keeps the index tiny relative to log size while still bounding
  scan cost per lookup.
- **Pull-based replication over push-based**: gives followers control over their own fetch rate and
  simplifies backpressure — this is why Kafka chose it over push-based replication.
- **ISR-based leader election over "any replica can lead"**: guarantees no committed message is
  lost on failover, since only replicas known to be caught up are eligible.
- **Raft for controller election over ad-hoc heuristics**: a single Raft-elected controller commits
  every leadership change through a replicated log, so all brokers observe the same order of
  reassignments — this is what makes ISR-based failover safe under concurrent broker failures,
  and is exactly the problem KRaft was introduced to solve in real Kafka.
- **Custom binary TCP protocol for data-path traffic over reusing HTTP**: framing overhead and
  request/response semantics differ enough between "manage a cluster" and "stream millions of
  small records" that Kafka (and this project) treat them as separate protocols on separate ports.
