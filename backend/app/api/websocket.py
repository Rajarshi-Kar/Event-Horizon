"""Live push channel for the dashboard: broadcasts cluster stats every second
so the frontend can render moving charts (publish rate, lag, etc.) without
polling. Kept separate from the REST routers since it owns a background task.
"""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.deps import get_broker

router = APIRouter()


@router.websocket("/ws/cluster-stats")
async def cluster_stats(websocket: WebSocket):
    await websocket.accept()
    broker = get_broker()
    try:
        while True:
            topics = broker.topic_manager.list_topics()
            dead = set(broker.check_broker_failures())
            payload = {
                "active_brokers": len(broker.cluster_broker_ids) - len(dead),
                "topics": len(topics),
                "partitions": sum(t.partition_count for t in topics),
                "message_count": sum(
                    broker.high_water_mark(t.name, p.partition_id)
                    for t in topics
                    for p in t.partitions.values()
                ),
            }
            await websocket.send_json(payload)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
