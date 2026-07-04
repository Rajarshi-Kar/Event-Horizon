"""Consumer group coordination: membership, partition ownership, and offsets.

Mirrors Kafka's consumer-group model at a conceptual level: partitions of a
topic are divided as evenly as possible across the group's members (a range
assignor), each member owns a disjoint subset, and the group tracks a
committed offset per partition so consumption can resume after a restart or
rebalance. Any membership change bumps `generation_id` and triggers a
rebalance, matching Kafka's join/sync-group protocol semantics without the
full wire protocol.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class RebalanceEvent:
    generation_id: int
    timestamp_ms: int
    members: list[str]


@dataclass
class ConsumerGroup:
    group_id: str
    topic: str
    num_partitions: int
    members: list[str] = field(default_factory=list)
    generation_id: int = 0
    committed_offsets: dict[int, int] = field(default_factory=dict)
    assignment: dict[str, list[int]] = field(default_factory=dict)
    rebalance_history: list[RebalanceEvent] = field(default_factory=list)

    def join(self, member_id: str) -> None:
        if member_id not in self.members:
            self.members.append(member_id)
            self._rebalance()

    def leave(self, member_id: str) -> None:
        if member_id in self.members:
            self.members.remove(member_id)
            self._rebalance()

    def _rebalance(self) -> None:
        self.generation_id += 1
        self.assignment = {m: [] for m in self.members}
        if self.members:
            for partition_id in range(self.num_partitions):
                member = self.members[partition_id % len(self.members)]
                self.assignment[member].append(partition_id)
        self.rebalance_history.append(
            RebalanceEvent(
                generation_id=self.generation_id,
                timestamp_ms=int(time.time() * 1000),
                members=list(self.members),
            )
        )

    def commit(self, partition_id: int, offset: int) -> None:
        self.committed_offsets[partition_id] = offset

    def lag(self, partition_id: int, high_water_mark: int) -> int:
        committed = self.committed_offsets.get(partition_id, 0)
        return max(0, high_water_mark - committed)

    def owner_of(self, partition_id: int) -> str | None:
        for member, partitions in self.assignment.items():
            if partition_id in partitions:
                return member
        return None
