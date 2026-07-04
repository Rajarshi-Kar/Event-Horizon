from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_broker
from app.api.schemas import CreateTopicRequest, PartitionView, TopicView
from app.auth.deps import get_current_user
from app.broker.core import Broker
from app.topic.manager import TopicAlreadyExistsError, TopicNotFoundError

router = APIRouter(prefix="/api/topics", tags=["topics"])


def _to_view(broker: Broker, topic_name: str) -> TopicView:
    topic = broker.topic_manager.get_topic(topic_name)
    partitions = []
    for p in topic.partitions.values():
        partitions.append(
            PartitionView(
                partition_id=p.partition_id,
                leader=p.leader,
                replicas=p.replicas,
                isr=sorted(p.isr),
                high_water_mark=broker.high_water_mark(topic_name, p.partition_id),
            )
        )
    return TopicView(
        name=topic.name,
        replication_factor=topic.replication_factor,
        retention_ms=topic.retention_ms,
        partitions=partitions,
    )


@router.get("", response_model=list[TopicView])
def list_topics(broker: Broker = Depends(get_broker)):
    return [_to_view(broker, t.name) for t in broker.topic_manager.list_topics()]


@router.post("", response_model=TopicView, status_code=201)
def create_topic(
    payload: CreateTopicRequest,
    broker: Broker = Depends(get_broker),
    _user=Depends(get_current_user),
):
    try:
        broker.create_topic(
            payload.name, payload.num_partitions, payload.replication_factor, payload.retention_ms
        )
    except TopicAlreadyExistsError:
        raise HTTPException(status_code=409, detail=f"Topic '{payload.name}' already exists")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _to_view(broker, payload.name)


@router.get("/{topic_name}", response_model=TopicView)
def get_topic(topic_name: str, broker: Broker = Depends(get_broker)):
    try:
        return _to_view(broker, topic_name)
    except TopicNotFoundError:
        raise HTTPException(status_code=404, detail=f"Topic '{topic_name}' not found")


@router.delete("/{topic_name}", status_code=204)
def delete_topic(
    topic_name: str,
    broker: Broker = Depends(get_broker),
    _user=Depends(get_current_user),
):
    try:
        broker.topic_manager.delete_topic(topic_name)
    except TopicNotFoundError:
        raise HTTPException(status_code=404, detail=f"Topic '{topic_name}' not found")
