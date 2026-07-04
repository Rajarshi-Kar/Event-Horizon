"""Broker: the top-level object composing topic/partition/replication/consumer
subsystems. This is the single entry point the API layer talks to; it never
exposes storage internals (segments, mmap buffers, etc.) directly.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from app.consensus.controller import ClusterController
from app.consumer.manager import ConsumerGroupManager
from app.core.logging import get_logger
from app.metrics.registry import MESSAGES_CONSUMED, MESSAGES_PRODUCED, PRODUCE_LATENCY
from app.partition.manager import PartitionManager
from app.replication.heartbeat import HeartbeatMonitor
from app.replication.replicator import PartitionReplicator
from app.topic.manager import TopicManager, TopicNotFoundError

log = get_logger(__name__)


@dataclass
class BrokerInfo:
    broker_id: int
    host: str
    port: int
    started_at_ms: int = field(default_factory=lambda: int(time.time() * 1000))


class Broker:
    def __init__(
        self,
        broker_id: int,
        data_dir: Path,
        cluster_broker_ids: list[int] | None = None,
        segment_max_bytes: int = 64 * 1024 * 1024,
        heartbeat_timeout_ms: int = 9000,
    ):
        self.info = BrokerInfo(broker_id=broker_id, host="localhost", port=9092 + broker_id)
        self.cluster_broker_ids = cluster_broker_ids or [broker_id]

        self.partition_manager = PartitionManager(data_dir, segment_max_bytes)
        self.topic_manager = TopicManager(self.partition_manager, self.cluster_broker_ids)
        self.consumer_groups = ConsumerGroupManager()
        self.heartbeats = HeartbeatMonitor(timeout_ms=heartbeat_timeout_ms)
        self.controller = ClusterController(self.cluster_broker_ids)
        self._replicators: dict[tuple[str, int], PartitionReplicator] = {}

        for bid in self.cluster_broker_ids:
            self.heartbeats.register(bid)

    def create_topic(self, name: str, num_partitions: int, replication_factor: int, retention_ms: int):
        topic = self.topic_manager.create_topic(name, num_partitions, replication_factor, retention_ms)
        for partition in topic.partitions.values():
            self._replicators[(name, partition.partition_id)] = PartitionReplicator(
                self.partition_manager, partition
            )
        return topic

    def produce(self, topic: str, partition_id: int, value: bytes, key: bytes | None = None) -> int:
        with PRODUCE_LATENCY.time():
            offset = self.partition_manager.append(topic, partition_id, value, key=key)
        replicator = self._replicators.get((topic, partition_id))
        if replicator:
            replicator.replicate_once()
        MESSAGES_PRODUCED.labels(topic=topic, partition=str(partition_id)).inc()
        log.info("message_produced", topic=topic, partition=partition_id, offset=offset)
        return offset

    def consume(self, topic: str, partition_id: int, offset: int, max_records: int = 500):
        records = self.partition_manager.read(topic, partition_id, offset, max_records=max_records)
        if records:
            MESSAGES_CONSUMED.labels(topic=topic, partition=str(partition_id)).inc(len(records))
        return records

    def high_water_mark(self, topic: str, partition_id: int) -> int:
        return self.partition_manager.high_water_mark(topic, partition_id)

    def replicator_for(self, topic: str, partition_id: int) -> PartitionReplicator | None:
        return self._replicators.get((topic, partition_id))

    def heartbeat(self, broker_id: int) -> None:
        self.heartbeats.heartbeat(broker_id)

    def check_broker_failures(self) -> list[int]:
        """Detect dead brokers and reassign leadership for any partition they led.

        Reassignment is committed through the Raft-elected controller
        (`self.controller`) so the decision is replicated the same way a real
        KRaft controller would record it, rather than each broker unilaterally
        picking its own successor.
        """
        dead = self.heartbeats.check_timeouts()
        for broker_id in dead:
            self.controller.reelect_if_needed()
            for replicator in self._replicators.values():
                metadata = replicator.metadata
                if metadata.leader != broker_id:
                    continue
                candidate = metadata.candidate_for_new_leader()
                if candidate is not None:
                    self.controller.propose_leader_change(metadata, candidate)
        return dead
