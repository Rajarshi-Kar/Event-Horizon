"""Sparse offset index for a log segment.

Maps a relative offset -> byte position in the segment file, similar to
Kafka's `.index` files. The index is sparse (one entry every N records) to
keep it small and mmap-friendly; lookups binary-search the sparse index then
scan forward in the segment.
"""
from __future__ import annotations

import mmap
import os
import struct
from pathlib import Path

_ENTRY = struct.Struct("<qq")  # relative_offset, position


class OffsetIndex:
    def __init__(self, path: Path, index_interval_bytes: int = 4096):
        self.path = path
        self.index_interval_bytes = index_interval_bytes
        self._bytes_since_last_entry = index_interval_bytes  # force first write
        if not path.exists():
            path.touch()
        self._entries: list[tuple[int, int]] = self._load()

    def _load(self) -> list[tuple[int, int]]:
        data = self.path.read_bytes()
        n = len(data) // _ENTRY.size
        return [_ENTRY.unpack_from(data, i * _ENTRY.size) for i in range(n)]

    def maybe_append(self, relative_offset: int, position: int, bytes_written_since: int) -> None:
        self._bytes_since_last_entry += bytes_written_since
        if self._bytes_since_last_entry >= self.index_interval_bytes:
            self.append(relative_offset, position)
            self._bytes_since_last_entry = 0

    def append(self, relative_offset: int, position: int) -> None:
        with open(self.path, "ab") as f:
            f.write(_ENTRY.pack(relative_offset, position))
        self._entries.append((relative_offset, position))

    def lookup_floor(self, relative_offset: int) -> int:
        """Return the byte position to start scanning from for `relative_offset`."""
        if not self._entries:
            return 0
        lo, hi = 0, len(self._entries) - 1
        best_pos = 0
        while lo <= hi:
            mid = (lo + hi) // 2
            entry_offset, entry_pos = self._entries[mid]
            if entry_offset <= relative_offset:
                best_pos = entry_pos
                lo = mid + 1
            else:
                hi = mid - 1
        return best_pos

    def __len__(self) -> int:
        return len(self._entries)
