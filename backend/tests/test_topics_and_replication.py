from pathlib import Path

import pytest

from app.partition.manager import PartitionManager
from app.replication.heartbeat import HeartbeatMonitor
from app.replication.replicator import PartitionReplicator
from app.topic.manager import TopicAlreadyExistsError, TopicManager


@pytest.fixture
def topic_manager(tmp_path: Path) -> TopicManager:
    pm = PartitionManager(tmp_path, segment_max_bytes=1024 * 1024)
    return TopicManager(pm, broker_ids=[1, 2, 3])


def test_create_topic_assigns_partitions_round_robin(topic_manager: TopicManager):
    topic = topic_manager.create_topic("orders", num_partitions=3, replication_factor=2, retention_ms=1000)
    assert topic.partition_count == 3
    assert topic.partitions[0].leader == 1
    assert topic.partitions[1].leader == 2
    assert topic.partitions[2].leader == 3
    assert topic.partitions[0].replicas == [1, 2]


def test_create_duplicate_topic_raises(topic_manager: TopicManager):
    topic_manager.create_topic("orders", 1, 1, 1000)
    with pytest.raises(TopicAlreadyExistsError):
        topic_manager.create_topic("orders", 1, 1, 1000)


def test_replication_factor_exceeding_broker_count_rejected(topic_manager: TopicManager):
    with pytest.raises(ValueError):
        topic_manager.create_topic("orders", 1, replication_factor=10, retention_ms=1000)


def test_replicator_replicates_and_expands_isr(topic_manager: TopicManager):
    topic = topic_manager.create_topic("orders", num_partitions=1, replication_factor=2, retention_ms=1000)
    metadata = topic.partitions[0]
    pm = topic_manager.partition_manager

    pm.append("orders", 0, b"hello", key=None)
    replicator = PartitionReplicator(pm, metadata)
    replicator.replicate_once()

    follower = metadata.followers()[0]
    assert replicator.follower_lag(follower) == 0
    assert follower in metadata.isr


def test_heartbeat_monitor_detects_dead_broker():
    monitor = HeartbeatMonitor(timeout_ms=-1)
    monitor.register(1)
    assert monitor.check_timeouts() == [1]
    monitor2 = HeartbeatMonitor(timeout_ms=5000)
    monitor2.register(1)
    monitor2.heartbeat(1)
    assert monitor2.is_alive(1)
