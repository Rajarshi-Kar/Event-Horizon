"""PartitionLog: the ordered, append-only sequence of records for one partition.

Composed of multiple `Segment`s, each covering a contiguous offset range.
Only the last (active) segment accepts writes; older segments are read-only
and are candidates for retention-based deletion.
"""
from __future__ import annotations

import time
from bisect import bisect_right
from pathlib import Path

from app.storage.record import Record
from app.storage.segment import Segment


class PartitionLog:
    def __init__(self, directory: Path, segment_max_bytes: int = 64 * 1024 * 1024):
        self.directory = directory
        self.segment_max_bytes = segment_max_bytes
        directory.mkdir(parents=True, exist_ok=True)
        self._segments: list[Segment] = self._load_segments()
        if not self._segments:
            self._segments.append(Segment(directory, base_offset=0, max_bytes=segment_max_bytes))

    def _load_segments(self) -> list[Segment]:
        bases = sorted(
            int(p.stem) for p in self.directory.glob("*.log")
        )
        return [Segment(self.directory, base, max_bytes=self.segment_max_bytes) for base in bases]

    @property
    def active_segment(self) -> Segment:
        return self._segments[-1]

    @property
    def log_start_offset(self) -> int:
        return self._segments[0].base_offset

    @property
    def log_end_offset(self) -> int:
        return self.active_segment.next_offset

    def append(self, value: bytes, key: bytes | None = None, timestamp_ms: int | None = None) -> int:
        if self.active_segment.is_full():
            self._roll_segment()
        ts = timestamp_ms if timestamp_ms is not None else int(time.time() * 1000)
        return self.active_segment.append(ts, key, value)

    def _roll_segment(self) -> None:
        new_base = self.active_segment.next_offset
        self._segments.append(Segment(self.directory, new_base, max_bytes=self.segment_max_bytes))

    def _segment_for_offset(self, offset: int) -> Segment | None:
        bases = [s.base_offset for s in self._segments]
        idx = bisect_right(bases, offset) - 1
        if idx < 0:
            return None
        return self._segments[idx]

    def read(self, offset: int, max_records: int = 500) -> list[Record]:
        if offset < self.log_start_offset:
            offset = self.log_start_offset
        results: list[Record] = []
        seg_index = max(0, bisect_right([s.base_offset for s in self._segments], offset) - 1)
        while seg_index < len(self._segments) and len(results) < max_records:
            seg = self._segments[seg_index]
            batch = seg.read_from(max(offset, seg.base_offset), max_records - len(results))
            results.extend(batch)
            seg_index += 1
        return results

    def truncate_before(self, retention_ms: int) -> int:
        """Delete whole segments older than retention_ms. Returns number deleted."""
        cutoff = int(time.time() * 1000) - retention_ms
        deleted = 0
        while len(self._segments) > 1:
            oldest = self._segments[0]
            newest_record_in_segment = oldest.read_from(oldest.base_offset, max_records=1)
            if not newest_record_in_segment or newest_record_in_segment[0].timestamp_ms > cutoff:
                break
            oldest.close()
            oldest.log_path.unlink(missing_ok=True)
            oldest.index_path.unlink(missing_ok=True)
            self._segments.pop(0)
            deleted += 1
        return deleted

    def close(self) -> None:
        for seg in self._segments:
            seg.close()
