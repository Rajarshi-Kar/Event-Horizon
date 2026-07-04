from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_broker
from app.api.schemas import ConsumerGroupJoinRequest, ConsumerGroupView
from app.broker.core import Broker

router = APIRouter(prefix="/api/consumer-groups", tags=["consumer-groups"])


def _to_view(broker: Broker, group_id: str) -> ConsumerGroupView:
    group = broker.consumer_groups.get(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Consumer group '{group_id}' not found")
    lag_by_partition = {
        pid: group.lag(pid, broker.high_water_mark(group.topic, pid)) for pid in range(group.num_partitions)
    }
    return ConsumerGroupView(
        group_id=group.group_id,
        topic=group.topic,
        generation_id=group.generation_id,
        members=group.members,
        assignment=group.assignment,
        lag_by_partition=lag_by_partition,
    )


@router.get("", response_model=list[ConsumerGroupView])
def list_groups(broker: Broker = Depends(get_broker)):
    return [_to_view(broker, g.group_id) for g in broker.consumer_groups.list_groups()]


@router.post("/{group_id}/join", response_model=ConsumerGroupView)
def join_group(
    group_id: str, topic: str, payload: ConsumerGroupJoinRequest, broker: Broker = Depends(get_broker)
):
    topic_meta = broker.topic_manager.get_topic(topic)
    group = broker.consumer_groups.get_or_create(group_id, topic, topic_meta.partition_count)
    group.join(payload.member_id)
    return _to_view(broker, group_id)


@router.post("/{group_id}/leave", response_model=ConsumerGroupView)
def leave_group(group_id: str, payload: ConsumerGroupJoinRequest, broker: Broker = Depends(get_broker)):
    group = broker.consumer_groups.get(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Consumer group '{group_id}' not found")
    group.leave(payload.member_id)
    return _to_view(broker, group_id)


@router.post("/{group_id}/commit", response_model=ConsumerGroupView)
def commit_offset(group_id: str, partition: int, offset: int, broker: Broker = Depends(get_broker)):
    group = broker.consumer_groups.get(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Consumer group '{group_id}' not found")
    group.commit(partition, offset)
    return _to_view(broker, group_id)
