from __future__ import annotations

from app.broker.core import Broker
from app.core.config import settings

_broker: Broker | None = None


def get_broker() -> Broker:
    global _broker
    if _broker is None:
        _broker = Broker(
            broker_id=settings.broker_id,
            data_dir=settings.data_dir,
            cluster_broker_ids=[1, 2, 3],
            segment_max_bytes=settings.segment_max_bytes,
            heartbeat_timeout_ms=settings.heartbeat_timeout_ms,
        )
    return _broker
