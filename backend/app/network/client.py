"""Minimal asyncio client for the raw TCP producer/consumer protocol.

Exists primarily so the wire protocol is exercised by an actual client rather
than only round-tripped in memory, and to give a starting point for a future
CLI producer/consumer tool.
"""
from __future__ import annotations

import asyncio
import struct

from app.network.protocol import (
    ErrorResponse,
    FetchRequest,
    FetchResponse,
    OpCode,
    ProduceAck,
    ProduceRequest,
    unframe,
)

_LENGTH_PREFIX = struct.Struct(">I")


class BrokerTcpClient:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    async def connect(self) -> None:
        self._reader, self._writer = await asyncio.open_connection(self.host, self.port)

    async def close(self) -> None:
        if self._writer is not None:
            self._writer.close()
            await self._writer.wait_closed()

    async def _send(self, data: bytes) -> tuple[OpCode, bytes]:
        assert self._writer is not None and self._reader is not None
        self._writer.write(data)
        await self._writer.drain()
        length_bytes = await self._reader.readexactly(_LENGTH_PREFIX.size)
        (length,) = _LENGTH_PREFIX.unpack(length_bytes)
        body = await self._reader.readexactly(length)
        return unframe(body)

    async def produce(self, topic: str, partition: int, value: bytes, key: bytes | None = None) -> int:
        request = ProduceRequest(topic=topic, partition=partition, key=key, value=value)
        opcode, payload = await self._send(request.encode())
        if opcode == OpCode.ERROR:
            raise RuntimeError(ErrorResponse.decode(payload).message)
        return ProduceAck.decode(payload).offset

    async def fetch(self, topic: str, partition: int, offset: int, max_records: int = 100):
        request = FetchRequest(topic=topic, partition=partition, offset=offset, max_records=max_records)
        opcode, payload = await self._send(request.encode())
        if opcode == OpCode.ERROR:
            raise RuntimeError(ErrorResponse.decode(payload).message)
        return FetchResponse.decode(payload).records
