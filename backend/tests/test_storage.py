import time
from pathlib import Path

import pytest

from app.storage.log import PartitionLog
from app.storage.record import CorruptRecordError, Record


def test_record_encode_decode_roundtrip():
    record = Record(offset=42, timestamp_ms=1234567890, key=b"key", value=b"value")
    encoded = record.encode()
    decoded, consumed = Record.decode(encoded)
    assert consumed == len(encoded)
    assert decoded == record


def test_record_null_key_roundtrip():
    record = Record(offset=0, timestamp_ms=1, key=None, value=b"payload")
    decoded, _ = Record.decode(record.encode())
    assert decoded.key is None
    assert decoded.value == b"payload"


def test_record_crc_detects_corruption():
    record = Record(offset=1, timestamp_ms=1, key=b"k", value=b"v")
    encoded = bytearray(record.encode())
    encoded[-1] ^= 0xFF  # corrupt CRC-adjacent byte
    with pytest.raises(CorruptRecordError):
        Record.decode(bytes(encoded))


def test_partition_log_append_and_read(tmp_path: Path):
    log = PartitionLog(tmp_path / "p0")
    offsets = [log.append(f"msg-{i}".encode()) for i in range(10)]
    assert offsets == list(range(10))
    assert log.log_end_offset == 10

    records = log.read(0, max_records=100)
    assert len(records) == 10
    assert [r.value for r in records] == [f"msg-{i}".encode() for i in range(10)]


def test_partition_log_read_from_middle(tmp_path: Path):
    log = PartitionLog(tmp_path / "p0")
    for i in range(5):
        log.append(f"msg-{i}".encode())

    records = log.read(2)
    assert [r.offset for r in records] == [2, 3, 4]


def test_partition_log_segment_rolling(tmp_path: Path):
    log = PartitionLog(tmp_path / "p0", segment_max_bytes=200)
    for i in range(50):
        log.append(f"payload-{i}".encode())
    assert len(log._segments) > 1
    records = log.read(0, max_records=1000)
    assert len(records) == 50
    assert [r.offset for r in records] == list(range(50))


def test_partition_log_recovers_after_reopen(tmp_path: Path):
    directory = tmp_path / "p0"
    log = PartitionLog(directory)
    for i in range(5):
        log.append(f"msg-{i}".encode())
    log.close()

    reopened = PartitionLog(directory)
    assert reopened.log_end_offset == 5
    records = reopened.read(0)
    assert len(records) == 5
