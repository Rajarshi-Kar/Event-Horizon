from app.consensus.controller import ClusterController
from app.partition.models import PartitionMetadata


def test_controller_elects_initial_leader():
    controller = ClusterController([1, 2, 3])
    assert controller.controller_id in {1, 2, 3}


def test_propose_leader_change_updates_partition_metadata():
    controller = ClusterController([1, 2, 3])
    metadata = PartitionMetadata(topic="orders", partition_id=0, replicas=[1, 2, 3], leader=1)

    accepted = controller.propose_leader_change(metadata, new_leader=2)
    assert accepted
    assert metadata.leader == 2
    assert metadata.leader_epoch == 1


def test_reelect_if_needed_is_noop_when_leader_present():
    controller = ClusterController([1, 2, 3])
    before = controller.controller_id
    assert controller.reelect_if_needed() == before
