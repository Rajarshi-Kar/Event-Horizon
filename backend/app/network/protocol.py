"""A small length-prefixed binary wire protocol for the raw TCP producer/consumer
path (as distinct from the JSON-over-HTTP REST API).

Real Kafka's wire protocol is a custom binary format over plain TCP sockets —
not HTTP — because request framing, batching, and zero-copy sends matter for
throughput. This module implements a minimal analogue: every request/response
is `[4-byte big-endian length][1-byte opcode][payload]`, where payload fields
are themselves length-prefixed. It's intentionally simple (no batching, no
compression) but demonstrates the same "define your own framing over a raw
socket" skill the real thing requires.

Opcodes:
    0x01 PRODUCE   -> topic, partition, key (nullable), value
    0x02 PRODUCE_ACK -> offset
    0x03 FETCH     -> topic, partition, offset, max_records
    0x04 FETCH_RESP -> record count, then repeated (offset, timestamp, key, value)
    0x05 ERROR     -> message
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from enum import IntEnum

_U32 = struct.Struct(">I")
_U64 = struct.Struct(">Q")
_NULL_LEN = 0xFFFFFFFF


class OpCode(IntEnum):
    PRODUCE = 0x01
    PRODUCE_ACK = 0x02
    FETCH = 0x03
    FETCH_RESP = 0x04
    ERROR = 0x05


def _write_bytes(buf: bytearray, data: bytes | None) -> None:
    if data is None:
        buf += _U32.pack(_NULL_LEN)
    else:
        buf += _U32.pack(len(data))
        buf += data


def _read_bytes(data: bytes, pos: int) -> tuple[bytes | None, int]:
    (length,) = _U32.unpack_from(data, pos)
    pos += _U32.size
    if length == _NULL_LEN:
        return None, pos
    value = data[pos : pos + length]
    return value, pos + length


def _write_str(buf: bytearray, s: str) -> None:
    _write_bytes(buf, s.encode("utf-8"))


def _read_str(data: bytes, pos: int) -> tuple[str, int]:
    raw, pos = _read_bytes(data, pos)
    assert raw is not None
    return raw.decode("utf-8"), pos


@dataclass
class ProduceRequest:
    topic: str
    partition: int
    key: bytes | None
    value: bytes

    def encode(self) -> bytes:
        buf = bytearray()
        _write_str(buf, self.topic)
        buf += _U32.pack(self.partition)
        _write_bytes(buf, self.key)
        _write_bytes(buf, self.value)
        return frame(OpCode.PRODUCE, bytes(buf))

    @staticmethod
    def decode(payload: bytes) -> "ProduceRequest":
        topic, pos = _read_str(payload, 0)
        (partition,) = _U32.unpack_from(payload, pos)
        pos += _U32.size
        key, pos = _read_bytes(payload, pos)
        value, pos = _read_bytes(payload, pos)
        assert value is not None
        return ProduceRequest(topic=topic, partition=partition, key=key, value=value)


@dataclass
class ProduceAck:
    offset: int

    def encode(self) -> bytes:
        return frame(OpCode.PRODUCE_ACK, _U64.pack(self.offset))

    @staticmethod
    def decode(payload: bytes) -> "ProduceAck":
        (offset,) = _U64.unpack_from(payload, 0)
        return ProduceAck(offset=offset)


@dataclass
class FetchRequest:
    topic: str
    partition: int
    offset: int
    max_records: int

    def encode(self) -> bytes:
        buf = bytearray()
        _write_str(buf, self.topic)
        buf += _U32.pack(self.partition)
        buf += _U64.pack(self.offset)
        buf += _U32.pack(self.max_records)
        return frame(OpCode.FETCH, bytes(buf))

    @staticmethod
    def decode(payload: bytes) -> "FetchRequest":
        topic, pos = _read_str(payload, 0)
        (partition,) = _U32.unpack_from(payload, pos)
        pos += _U32.size
        (offset,) = _U64.unpack_from(payload, pos)
        pos += _U64.size
        (max_records,) = _U32.unpack_from(payload, pos)
        return FetchRequest(topic=topic, partition=partition, offset=offset, max_records=max_records)


@dataclass
class FetchedRecord:
    offset: int
    timestamp_ms: int
    key: bytes | None
    value: bytes


@dataclass
class FetchResponse:
    records: list[FetchedRecord]

    def encode(self) -> bytes:
        buf = bytearray()
        buf += _U32.pack(len(self.records))
        for r in self.records:
            buf += _U64.pack(r.offset)
            buf += _U64.pack(r.timestamp_ms)
            _write_bytes(buf, r.key)
            _write_bytes(buf, r.value)
        return frame(OpCode.FETCH_RESP, bytes(buf))

    @staticmethod
    def decode(payload: bytes) -> "FetchResponse":
        (count,) = _U32.unpack_from(payload, 0)
        pos = _U32.size
        records = []
        for _ in range(count):
            (offset,) = _U64.unpack_from(payload, pos)
            pos += _U64.size
            (timestamp_ms,) = _U64.unpack_from(payload, pos)
            pos += _U64.size
            key, pos = _read_bytes(payload, pos)
            value, pos = _read_bytes(payload, pos)
            assert value is not None
            records.append(FetchedRecord(offset=offset, timestamp_ms=timestamp_ms, key=key, value=value))
        return FetchResponse(records=records)


@dataclass
class ErrorResponse:
    message: str

    def encode(self) -> bytes:
        buf = bytearray()
        _write_str(buf, self.message)
        return frame(OpCode.ERROR, bytes(buf))

    @staticmethod
    def decode(payload: bytes) -> "ErrorResponse":
        message, _ = _read_str(payload, 0)
        return ErrorResponse(message=message)


def frame(opcode: OpCode, payload: bytes) -> bytes:
    """Wrap an opcode + payload with the 4-byte length prefix used for TCP framing."""
    body = bytes([opcode]) + payload
    return _U32.pack(len(body)) + body


def unframe(body: bytes) -> tuple[OpCode, bytes]:
    """Split a length-delimited frame's body (length prefix already stripped) into
    (opcode, payload)."""
    return OpCode(body[0]), body[1:]
