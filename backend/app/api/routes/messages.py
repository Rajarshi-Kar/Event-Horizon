from __future__ import annotations

import base64

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_broker
from app.api.schemas import ConsumeResponse, ProduceRequest, ProduceResponse, RecordView
from app.broker.core import Broker
from app.topic.manager import TopicNotFoundError

router = APIRouter(prefix="/api/topics/{topic_name}", tags=["messages"])


def _partition_for_key(broker: Broker, topic_name: str, key: str | None) -> int:
    topic = broker.topic_manager.get_topic(topic_name)
    if key is None:
        return 0
    return hash(key) % topic.partition_count


@router.post("/partitions/{partition_id}/produce", response_model=ProduceResponse)
def produce(
    topic_name: str,
    partition_id: int,
    payload: ProduceRequest,
    broker: Broker = Depends(get_broker),
):
    try:
        offset = broker.produce(
            topic_name,
            partition_id,
            payload.value.encode("utf-8"),
            key=payload.key.encode("utf-8") if payload.key else None,
        )
    except (KeyError, TopicNotFoundError):
        raise HTTPException(status_code=404, detail="Topic or partition not found")
    return ProduceResponse(partition=partition_id, offset=offset)


@router.get("/partitions/{partition_id}/consume", response_model=ConsumeResponse)
def consume(
    topic_name: str,
    partition_id: int,
    offset: int = Query(default=0, ge=0),
    max_records: int = Query(default=100, ge=1, le=1000),
    broker: Broker = Depends(get_broker),
):
    try:
        records = broker.consume(topic_name, partition_id, offset, max_records=max_records)
        hwm = broker.high_water_mark(topic_name, partition_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Topic or partition not found")

    views = []
    for r in records:
        try:
            value_str = r.value.decode("utf-8")
        except UnicodeDecodeError:
            value_str = base64.b64encode(r.value).decode("ascii")
        key_str = None
        if r.key is not None:
            try:
                key_str = r.key.decode("utf-8")
            except UnicodeDecodeError:
                key_str = base64.b64encode(r.key).decode("ascii")
        views.append(RecordView(offset=r.offset, timestamp_ms=r.timestamp_ms, key=key_str, value=value_str))

    next_offset = records[-1].offset + 1 if records else offset
    return ConsumeResponse(records=views, next_offset=next_offset, high_water_mark=hwm)
