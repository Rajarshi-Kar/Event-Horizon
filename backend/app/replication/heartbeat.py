"""Broker liveness tracking used to trigger leader election on failure.

Every broker is expected to heartbeat within `timeout_ms`. A monitor loop
(driven by the broker's asyncio event loop) calls `check_timeouts()`
periodically; any broker whose last heartbeat is older than the timeout is
reported as dead so the controller can re-elect leaders for its partitions.
"""
from __future__ import annotations

import time


class HeartbeatMonitor:
    def __init__(self, timeout_ms: int = 9000):
        self.timeout_ms = timeout_ms
        self._last_seen: dict[int, float] = {}

    def register(self, broker_id: int) -> None:
        self._last_seen[broker_id] = time.time()

    def heartbeat(self, broker_id: int) -> None:
        self._last_seen[broker_id] = time.time()

    def is_alive(self, broker_id: int) -> bool:
        last = self._last_seen.get(broker_id)
        if last is None:
            return False
        return (time.time() - last) * 1000 <= self.timeout_ms

    def check_timeouts(self) -> list[int]:
        return [b for b in self._last_seen if not self.is_alive(b)]
