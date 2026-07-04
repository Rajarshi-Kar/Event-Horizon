"""ClusterController: the Raft-elected authority for partition leader assignment.

Wraps a `RaftCluster` and exposes the one operation the rest of the broker
needs: "given that broker X just died, who should lead its partitions now."
The actual decision (proposed by whichever node is currently Raft leader) is
replicated through the Raft log, so every controller-eligible node agrees on
the same sequence of leadership changes — this is what KRaft replaced
ZooKeeper with in real Kafka.
"""
from __future__ import annotations

from app.consensus.raft import RaftCluster
from app.partition.models import PartitionMetadata


class ClusterController:
    def __init__(self, node_ids: list[int]):
        self.raft = RaftCluster(node_ids)
        # Deterministically elect an initial controller so the cluster is usable
        # immediately, mirroring a bootstrap election on cluster startup.
        self.raft.nodes[node_ids[0]].start_election()

    @property
    def controller_id(self) -> int | None:
        leader = self.raft.leader()
        return leader.node_id if leader else None

    def reelect_if_needed(self) -> int | None:
        """If there is no current Raft leader, have the lowest-id node run an election."""
        if self.raft.leader() is not None:
            return self.controller_id
        candidate = min(self.raft.nodes)
        self.raft.nodes[candidate].start_election()
        return self.controller_id

    def propose_leader_change(self, metadata: PartitionMetadata, new_leader: int) -> bool:
        """Replicate a partition-leader reassignment through the Raft log, then apply it."""
        leader_node = self.raft.leader()
        if leader_node is None:
            self.reelect_if_needed()
            leader_node = self.raft.leader()
        if leader_node is None:
            return False

        accepted = leader_node.propose(
            {
                "type": "assign_partition_leader",
                "topic": metadata.topic,
                "partition": metadata.partition_id,
                "leader": new_leader,
            }
        )
        if accepted:
            metadata.leader = new_leader
            metadata.leader_epoch += 1
        return accepted
