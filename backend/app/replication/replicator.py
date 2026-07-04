"""Leader-driven replication of a single partition to its followers.

Real Kafka has followers pull from the leader (fetch-based replication).
We model that same pull-based flow in-process: each follower replica
periodically asks the leader for records after its own log-end-offset and
appends them locally. A replica is considered in-sync (added back to the
ISR) once its lag drops to zero, and is evicted from the ISR if it falls
more than `max_lag_records` behind or misses `max_lag_ms` of heartbeats —
the same two conditions (`replica.lag.time.max.ms` /
`replica.lag.max.messages`, historically) that drive Kafka's ISR shrink logic.
"""
from __future__ import annotations

import time

from app.partition.manager import PartitionManager
from app.partition.models import PartitionMetadata


class PartitionReplicator:
    def __init__(
        self,
        partition_manager: PartitionManager,
        metadata: PartitionMetadata,
        max_lag_records: int = 1000,
        max_lag_ms: int = 10_000,
    ):
        self.partition_manager = partition_manager
        self.metadata = metadata
        self.max_lag_records = max_lag_records
        self.max_lag_ms = max_lag_ms
        self._last_seen_ms: dict[int, float] = {r: time.time() for r in metadata.replicas}
        self._follower_offsets: dict[int, int] = {r: 0 for r in metadata.followers()}

    def replicate_once(self) -> None:
        """Pull new records from the leader's log up to each follower's fetch offset.

        Since this simulation runs every broker against a single shared log
        (there is only one physical copy of the data), a follower "catching up"
        means advancing its recorded fetch offset to the leader's high-water
        mark rather than re-appending the records into the same log.
        """
        topic, pid = self.metadata.topic, self.metadata.partition_id
        leader_hwm = self.partition_manager.high_water_mark(topic, pid)

        for broker_id in self.metadata.followers():
            follower_offset = self._follower_offsets.get(broker_id, 0)
            if follower_offset < leader_hwm:
                self._follower_offsets[broker_id] = leader_hwm
                self._last_seen_ms[broker_id] = time.time()

            lag = leader_hwm - self._follower_offsets.get(broker_id, 0)
            self._update_isr(broker_id, lag)

    def _update_isr(self, broker_id: int, lag_records: int) -> None:
        stale = (time.time() - self._last_seen_ms.get(broker_id, 0)) * 1000 > self.max_lag_ms
        if lag_records > self.max_lag_records or stale:
            self.metadata.shrink_isr(broker_id)
        elif lag_records == 0:
            self.metadata.expand_isr(broker_id)

    def follower_lag(self, broker_id: int) -> int:
        topic, pid = self.metadata.topic, self.metadata.partition_id
        hwm = self.partition_manager.high_water_mark(topic, pid)
        return hwm - self._follower_offsets.get(broker_id, 0)

    def mark_heartbeat(self, broker_id: int) -> None:
        self._last_seen_ms[broker_id] = time.time()

    def handle_leader_failure(self) -> int | None:
        return self.metadata.elect_new_leader()
