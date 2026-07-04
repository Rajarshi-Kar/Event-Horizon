from __future__ import annotations

from dataclasses import dataclass, field

from app.partition.models import PartitionMetadata


@dataclass
class TopicMetadata:
    name: str
    replication_factor: int
    retention_ms: int
    partitions: dict[int, PartitionMetadata] = field(default_factory=dict)

    @property
    def partition_count(self) -> int:
        return len(self.partitions)
