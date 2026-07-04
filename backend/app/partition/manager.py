"""PartitionManager owns the on-disk logs for every partition hosted locally.

The Broker/TopicManager layers talk to partitions only through this class,
which is responsible for creating partition directories, routing appends and
reads to the correct `PartitionLog`, and reporting high-water marks used by
replication and consumer-group offset validation.
"""
from __future__ import annotations

from pathlib import Path

from app.storage.log import PartitionLog
from app.storage.record import Record


class PartitionManager:
    def __init__(self, data_dir: Path, segment_max_bytes: int):
        self.data_dir = data_dir
        self.segment_max_bytes = segment_max_bytes
        self._logs: dict[tuple[str, int], PartitionLog] = {}

    def _key(self, topic: str, partition_id: int) -> tuple[str, int]:
        return (topic, partition_id)

    def create_partition(self, topic: str, partition_id: int) -> PartitionLog:
        key = self._key(topic, partition_id)
        if key in self._logs:
            return self._logs[key]
        directory = self.data_dir / topic / f"partition-{partition_id}"
        log = PartitionLog(directory, segment_max_bytes=self.segment_max_bytes)
        self._logs[key] = log
        return log

    def get(self, topic: str, partition_id: int) -> PartitionLog | None:
        return self._logs.get(self._key(topic, partition_id))

    def append(self, topic: str, partition_id: int, value: bytes, key: bytes | None = None) -> int:
        log = self._logs.get(self._key(topic, partition_id))
        if log is None:
            raise KeyError(f"No such partition {topic}-{partition_id}")
        return log.append(value, key=key)

    def read(self, topic: str, partition_id: int, offset: int, max_records: int = 500) -> list[Record]:
        log = self._logs.get(self._key(topic, partition_id))
        if log is None:
            raise KeyError(f"No such partition {topic}-{partition_id}")
        return log.read(offset, max_records=max_records)

    def high_water_mark(self, topic: str, partition_id: int) -> int:
        log = self._logs.get(self._key(topic, partition_id))
        if log is None:
            raise KeyError(f"No such partition {topic}-{partition_id}")
        return log.log_end_offset

    def delete_topic_partitions(self, topic: str) -> None:
        to_remove = [k for k in self._logs if k[0] == topic]
        for key in to_remove:
            self._logs[key].close()
            del self._logs[key]
