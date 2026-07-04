from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_broker
from app.broker.core import Broker
from app.consensus.raft import RaftState

router = APIRouter(prefix="/api/cluster", tags=["cluster"])


@router.get("/controller")
def get_controller(broker: Broker = Depends(get_broker)):
    controller = broker.controller
    controller.reelect_if_needed()
    nodes = [
        {
            "node_id": node.node_id,
            "state": node.state.name,
            "term": node.current_term,
            "is_controller": node.state == RaftState.LEADER,
        }
        for node in controller.raft.nodes.values()
    ]
    return {"controller_id": controller.controller_id, "nodes": nodes}
