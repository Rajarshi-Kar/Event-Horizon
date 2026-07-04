from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_broker
from app.api.schemas import BrokerView
from app.broker.core import Broker

router = APIRouter(prefix="/api/brokers", tags=["brokers"])


@router.get("", response_model=list[BrokerView])
def list_brokers(broker: Broker = Depends(get_broker)):
    dead = set(broker.check_broker_failures())
    return [
        BrokerView(
            broker_id=bid,
            host="localhost",
            port=9092 + bid,
            alive=bid not in dead,
            started_at_ms=broker.info.started_at_ms,
        )
        for bid in broker.cluster_broker_ids
    ]


@router.post("/{broker_id}/heartbeat", status_code=204)
def heartbeat(broker_id: int, broker: Broker = Depends(get_broker)):
    broker.heartbeat(broker_id)
