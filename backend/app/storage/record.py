"""Binary record format used inside a log segment.

Layout (little endian):
    offset      : uint64
    timestamp   : uint64 (ms since epoch)
    key_len     : uint32 (0xFFFFFFFF means null key)
    value_len   : uint32
    key         : bytes[key_len]
    value       : bytes[value_len]
    crc32       : uint32 (over timestamp..value, i.e. everything except offset/crc itself)

This mirrors Kafka's approach of storing the offset outside the CRC-checked
region so segments can be reindexed without recomputing checksums.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

_HEADER = struct.Struct("<QQII")  # offset, timestamp, key_len, value_len
_NULL_LEN = 0xFFFFFFFF
_CRC = struct.Struct("<I")


@dataclass(frozen=True, slots=True)
class Record:
    offset: int
    timestamp_ms: int
    key: bytes | None
    value: bytes

    def encode(self) -> bytes:
        key_len = _NULL_LEN if self.key is None else len(self.key)
        header = _HEADER.pack(self.offset, self.timestamp_ms, key_len, len(self.value))
        body = (self.key or b"") + self.value
        crc = zlib.crc32(header[8:] + body)  # skip offset field
        return header + body + _CRC.pack(crc)

    @staticmethod
    def decode(buf: bytes, at: int = 0) -> tuple["Record", int]:
        """Decode one record starting at `at`. Returns (record, bytes_consumed)."""
        offset, timestamp_ms, key_len, value_len = _HEADER.unpack_from(buf, at)
        pos = at + _HEADER.size
        key_len_actual = 0 if key_len == _NULL_LEN else key_len
        key = None if key_len == _NULL_LEN else bytes(buf[pos : pos + key_len_actual])
        pos += key_len_actual
        value = bytes(buf[pos : pos + value_len])
        pos += value_len
        (stored_crc,) = _CRC.unpack_from(buf, pos)
        pos += _CRC.size

        header_no_offset = buf[at + 8 : at + _HEADER.size]
        body = buf[at + _HEADER.size : pos - _CRC.size]
        computed_crc = zlib.crc32(bytes(header_no_offset) + bytes(body))
        if computed_crc != stored_crc:
            raise CorruptRecordError(f"CRC mismatch at position {at}: expected {stored_crc}, got {computed_crc}")

        return Record(offset, timestamp_ms, key, value), pos - at

    @property
    def size(self) -> int:
        key_len = 0 if self.key is None else len(self.key)
        return _HEADER.size + key_len + len(self.value) + _CRC.size


class CorruptRecordError(Exception):
    """Raised when a record's CRC does not match its contents."""
