"""In-memory domain model for a partition's replica assignment and ISR state.

Mirrors Kafka's metadata model: each partition has a designated leader
broker, a fixed replica set (assigned at creation time), and an In-Sync
Replica (ISR) subset that shrinks when a follower falls behind and grows
back once it catches up. Only ISR members are eligible to become leader,
which is what prevents committed data loss on failover.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PartitionMetadata:
    topic: str
    partition_id: int
    replicas: list[int]
    leader: int
    isr: set[int] = field(default_factory=set)
    leader_epoch: int = 0

    def __post_init__(self) -> None:
        if not self.isr:
            self.isr = set(self.replicas)

    def shrink_isr(self, broker_id: int) -> None:
        self.isr.discard(broker_id)

    def expand_isr(self, broker_id: int) -> None:
        if broker_id in self.replicas:
            self.isr.add(broker_id)

    def candidate_for_new_leader(self) -> int | None:
        """Pick the next leader from the ISR, excluding the current (presumed dead) leader,
        without mutating state — the actual assignment is committed through Raft
        (see `ClusterController.propose_leader_change`) so every controller-eligible
        node agrees on the same leadership history.
        """
        candidates = sorted(b for b in self.isr if b != self.leader)
        return candidates[0] if candidates else None

    def elect_new_leader(self) -> int | None:
        """Pick a new leader from the ISR and apply it directly (no consensus).

        Kept for callers that don't have a `ClusterController` wired in (e.g.
        standalone replicator tests); production failover goes through
        `ClusterController.propose_leader_change` instead.
        """
        candidate = self.candidate_for_new_leader()
        if candidate is None:
            return None
        self.leader = candidate
        self.leader_epoch += 1
        return self.leader

    def followers(self) -> list[int]:
        return [r for r in self.replicas if r != self.leader]
