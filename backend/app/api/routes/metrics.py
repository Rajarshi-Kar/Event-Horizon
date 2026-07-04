from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.api.deps import get_broker
from app.broker.core import Broker
from app.metrics.registry import BROKERS_ALIVE, CONSUMER_LAG, ISR_SIZE, PARTITIONS_TOTAL, TOPICS_TOTAL

router = APIRouter(tags=["metrics"])


def _refresh_gauges(broker: Broker) -> tuple[list, set[int]]:
    topics = broker.topic_manager.list_topics()
    dead = set(broker.check_broker_failures())

    TOPICS_TOTAL.set(len(topics))
    PARTITIONS_TOTAL.set(sum(t.partition_count for t in topics))
    BROKERS_ALIVE.set(len(broker.cluster_broker_ids) - len(dead))
    for topic in topics:
        for p in topic.partitions.values():
            ISR_SIZE.labels(topic=topic.name, partition=str(p.partition_id)).set(len(p.isr))
    for group in broker.consumer_groups.list_groups():
        for pid in range(group.num_partitions):
            lag = group.lag(pid, broker.high_water_mark(group.topic, pid))
            CONSUMER_LAG.labels(group=group.group_id, partition=str(pid)).set(lag)
    return topics, dead


@router.get("/metrics")
def metrics(broker: Broker = Depends(get_broker)):
    _refresh_gauges(broker)
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/api/dashboard/summary")
def dashboard_summary(broker: Broker = Depends(get_broker)):
    topics, dead = _refresh_gauges(broker)
    total_messages = sum(
        broker.high_water_mark(t.name, p.partition_id) for t in topics for p in t.partitions.values()
    )
    total_lag = sum(
        group.lag(pid, broker.high_water_mark(group.topic, pid))
        for group in broker.consumer_groups.list_groups()
        for pid in range(group.num_partitions)
    )

    return {
        "active_brokers": len(broker.cluster_broker_ids) - len(dead),
        "total_brokers": len(broker.cluster_broker_ids),
        "topics": len(topics),
        "partitions": sum(t.partition_count for t in topics),
        "message_count": total_messages,
        "consumer_lag": total_lag,
    }
