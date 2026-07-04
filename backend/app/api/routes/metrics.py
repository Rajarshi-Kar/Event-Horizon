from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest

from app.api.deps import get_broker
from app.broker.core import Broker

router = APIRouter(tags=["metrics"])

TOPIC_COUNT = Gauge("eventhorizon_topics_total", "Number of topics")
PARTITION_COUNT = Gauge("eventhorizon_partitions_total", "Number of partitions")
STORAGE_USED_BYTES = Gauge("eventhorizon_storage_used_bytes", "Approximate bytes stored")


@router.get("/metrics")
def metrics(broker: Broker = Depends(get_broker)):
    topics = broker.topic_manager.list_topics()
    TOPIC_COUNT.set(len(topics))
    PARTITION_COUNT.set(sum(t.partition_count for t in topics))
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/api/dashboard/summary")
def dashboard_summary(broker: Broker = Depends(get_broker)):
    topics = broker.topic_manager.list_topics()
    dead = set(broker.check_broker_failures())
    total_messages = 0
    total_lag = 0
    for topic in topics:
        for p in topic.partitions.values():
            total_messages += broker.high_water_mark(topic.name, p.partition_id)
    for group in broker.consumer_groups.list_groups():
        for pid in range(group.num_partitions):
            total_lag += group.lag(pid, broker.high_water_mark(group.topic, pid))

    return {
        "active_brokers": len(broker.cluster_broker_ids) - len(dead),
        "total_brokers": len(broker.cluster_broker_ids),
        "topics": len(topics),
        "partitions": sum(t.partition_count for t in topics),
        "message_count": total_messages,
        "consumer_lag": total_lag,
    }
