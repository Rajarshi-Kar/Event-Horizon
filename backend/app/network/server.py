"""Raw-socket TCP server for the producer/consumer data path.

This runs alongside the FastAPI/HTTP server as a second listener: HTTP is for
cluster management (topics, consumer groups, dashboards), while this socket
server is the high-throughput data path, mirroring how real Kafka clients
never speak HTTP to the broker at all. Framing is 4-byte-length-prefixed
(see `protocol.py`); one `asyncio` connection is handled per client, and each
frame is dispatched synchronously against the shared `Broker`.
"""
from __future__ import annotations

import asyncio
import struct

from app.broker.core import Broker
from app.network.protocol import (
    ErrorResponse,
    FetchedRecord,
    FetchRequest,
    FetchResponse,
    OpCode,
    ProduceAck,
    ProduceRequest,
    frame,
    unframe,
)

_LENGTH_PREFIX = struct.Struct(">I")


class BrokerTcpServer:
    def __init__(self, broker: Broker, host: str = "0.0.0.0", port: int = 9200):
        self.broker = broker
        self.host = host
        self.port = port
        self._server: asyncio.base_events.Server | None = None

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle_client, self.host, self.port)

    async def serve_forever(self) -> None:
        if self._server is None:
            await self.start()
        assert self._server is not None
        async with self._server:
            await self._server.serve_forever()

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while True:
                length_bytes = await reader.readexactly(_LENGTH_PREFIX.size)
                (length,) = _LENGTH_PREFIX.unpack(length_bytes)
                body = await reader.readexactly(length)
                opcode, payload = unframe(body)
                response = self._dispatch(opcode, payload)
                writer.write(response)
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionResetError):
            pass
        finally:
            writer.close()

    def _dispatch(self, opcode: OpCode, payload: bytes) -> bytes:
        try:
            if opcode == OpCode.PRODUCE:
                request = ProduceRequest.decode(payload)
                offset = self.broker.produce(request.topic, request.partition, request.value, key=request.key)
                return ProduceAck(offset=offset).encode()
            if opcode == OpCode.FETCH:
                request = FetchRequest.decode(payload)
                records = self.broker.consume(
                    request.topic, request.partition, request.offset, max_records=request.max_records
                )
                fetched = [
                    FetchedRecord(offset=r.offset, timestamp_ms=r.timestamp_ms, key=r.key, value=r.value)
                    for r in records
                ]
                return FetchResponse(records=fetched).encode()
            return ErrorResponse(message=f"Unknown opcode {opcode}").encode()
        except KeyError as exc:
            return ErrorResponse(message=str(exc)).encode()
