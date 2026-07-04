# EventHorizon Architecture

EventHorizon is a learning-oriented reimplementation of the core ideas behind Apache Kafka: an
append-only, partitioned, replicated commit log with consumer-group based parallel consumption.

## Layers (top to bottom)

```
Frontend (React) --REST/WebSocket--> Broker (FastAPI)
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

### Replication (`app/replication`)

- `PartitionReplicator` simulates Kafka's pull-based replication: followers advance their fetch
  offset toward the leader's high-water mark. A follower is evicted from the ISR if it falls more
  than `max_lag_records` behind or hasn't been heard from within `max_lag_ms` — mirroring Kafka's
  historical `replica.lag.max.messages` / `replica.lag.time.max.ms` configs.
- `HeartbeatMonitor` tracks per-broker liveness; a broker that misses its heartbeat window is
  considered dead, which triggers `elect_new_leader()` on any partition it led (promoting the
  lowest-numbered remaining ISR member — a simple, deterministic policy sufficient for a learning
  system without a full Raft implementation).

### Consumer groups (`app/consumer`)

- `ConsumerGroup` implements range-assignor style partition ownership: partitions are divided as
  evenly as possible across members. Any join/leave bumps `generation_id` and triggers a rebalance,
  mirroring Kafka's join-group/sync-group generation semantics.
- Committed offsets are tracked per partition so consumer lag (`high_water_mark - committed_offset`)
  can be reported to the dashboard.

### API layer (`app/api`)

FastAPI routers expose topics, produce/consume, consumer-group, broker, and metrics endpoints. The
API is the *only* way the frontend talks to the broker — it never sees segment files, mmap buffers,
or internal replication bookkeeping. A WebSocket endpoint (`/ws/cluster-stats`) pushes live cluster
stats once a second for the dashboard's real-time charts.

## Why these design choices

- **Append-only segments over a single growing file**: enables O(1) retention (delete whole files)
  and bounds the size of any single mmap.
- **Sparse index over dense index**: keeps the index tiny relative to log size while still bounding
  scan cost per lookup.
- **Pull-based replication over push-based**: gives followers control over their own fetch rate and
  simplifies backpressure — this is why Kafka chose it over push-based replication.
- **ISR-based leader election over "any replica can lead"**: guarantees no committed message is
  lost on failover, since only replicas known to be caught up are eligible.
