"""TopicManager: creates/deletes topics and assigns partitions to brokers.

Partition assignment here uses a simple round-robin placement (like Kafka's
default assignor when no rack-awareness is configured): partition N's
preferred leader is broker `N % len(brokers)`, and replicas are the next
`replication_factor` brokers in the ring. This spreads leadership evenly
across the cluster without any extra bookkeeping.
"""
from __future__ import annotations

from app.partition.manager import PartitionManager
from app.partition.models import PartitionMetadata
from app.topic.models import TopicMetadata


class TopicAlreadyExistsError(Exception):
    pass


class TopicNotFoundError(Exception):
    pass


class TopicManager:
    def __init__(self, partition_manager: PartitionManager, broker_ids: list[int]):
        self.partition_manager = partition_manager
        self.broker_ids = broker_ids
        self._topics: dict[str, TopicMetadata] = {}

    def list_topics(self) -> list[TopicMetadata]:
        return list(self._topics.values())

    def get_topic(self, name: str) -> TopicMetadata:
        topic = self._topics.get(name)
        if topic is None:
            raise TopicNotFoundError(name)
        return topic

    def create_topic(
        self,
        name: str,
        num_partitions: int,
        replication_factor: int,
        retention_ms: int,
    ) -> TopicMetadata:
        if name in self._topics:
            raise TopicAlreadyExistsError(name)
        if replication_factor > len(self.broker_ids):
            raise ValueError("replication_factor cannot exceed number of brokers")

        topic = TopicMetadata(name=name, replication_factor=replication_factor, retention_ms=retention_ms)
        ring_size = len(self.broker_ids)
        for partition_id in range(num_partitions):
            leader_index = partition_id % ring_size
            replicas = [self.broker_ids[(leader_index + i) % ring_size] for i in range(replication_factor)]
            topic.partitions[partition_id] = PartitionMetadata(
                topic=name, partition_id=partition_id, replicas=replicas, leader=replicas[0]
            )
            self.partition_manager.create_partition(name, partition_id)

        self._topics[name] = topic
        return topic

    def delete_topic(self, name: str) -> None:
        if name not in self._topics:
            raise TopicNotFoundError(name)
        self.partition_manager.delete_topic_partitions(name)
        del self._topics[name]
