"""A single append-only log segment backed by a file on disk.

Kafka splits a partition's log into segments so that retention/cleanup can
drop whole files instead of rewriting one giant file, and so that indexing
stays cheap. Each segment covers a contiguous, half-open offset range
starting at `base_offset`.
"""
from __future__ import annotations

import mmap
import os
from pathlib import Path

from app.storage.index import OffsetIndex
from app.storage.record import Record

LOG_SUFFIX = ".log"
INDEX_SUFFIX = ".index"


class Segment:
    def __init__(self, directory: Path, base_offset: int, max_bytes: int = 64 * 1024 * 1024):
        self.directory = directory
        self.base_offset = base_offset
        self.max_bytes = max_bytes
        self.next_offset = base_offset

        directory.mkdir(parents=True, exist_ok=True)
        stem = f"{base_offset:020d}"
        self.log_path = directory / f"{stem}{LOG_SUFFIX}"
        self.index_path = directory / f"{stem}{INDEX_SUFFIX}"

        if not self.log_path.exists():
            self.log_path.touch()

        self._file = open(self.log_path, "r+b")
        self._file.seek(0, os.SEEK_END)
        self.size = self._file.tell()
        self.index = OffsetIndex(self.index_path)
        self._bytes_since_index = 0

        if self.size > 0:
            self._recover()

    def _recover(self) -> None:
        """Scan the log file to discover the true next_offset (crash recovery)."""
        data = self._file_mmap_read()
        pos = 0
        last_offset = self.base_offset - 1
        while pos < len(data):
            try:
                record, consumed = Record.decode(data, pos)
            except Exception:
                # Truncate trailing corrupt/partial record written before a crash.
                self._file.truncate(pos)
                self.size = pos
                break
            last_offset = record.offset
            pos += consumed
        self.next_offset = last_offset + 1

    def _file_mmap_read(self) -> bytes:
        self._file.flush()
        if self.size == 0:
            return b""
        with mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ) as m:
            return bytes(m[: self.size])

    def append(self, timestamp_ms: int, key: bytes | None, value: bytes) -> int:
        offset = self.next_offset
        record = Record(offset=offset, timestamp_ms=timestamp_ms, key=key, value=value)
        encoded = record.encode()

        position = self.size
        self._file.seek(position)
        self._file.write(encoded)
        self._file.flush()
        os.fsync(self._file.fileno())

        self.size += len(encoded)
        self.next_offset += 1
        self.index.maybe_append(offset - self.base_offset, position, len(encoded))
        return offset

    def read_from(self, offset: int, max_records: int = 500) -> list[Record]:
        if offset < self.base_offset or offset >= self.next_offset:
            return []
        relative = offset - self.base_offset
        start_pos = self.index.lookup_floor(relative)
        data = self._file_mmap_read()

        records: list[Record] = []
        pos = start_pos
        while pos < len(data) and len(records) < max_records:
            record, consumed = Record.decode(data, pos)
            pos += consumed
            if record.offset >= offset:
                records.append(record)
        return records

    def is_full(self) -> bool:
        return self.size >= self.max_bytes

    def close(self) -> None:
        self._file.close()
