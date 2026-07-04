from app.network.protocol import (
    ErrorResponse,
    FetchedRecord,
    FetchRequest,
    FetchResponse,
    OpCode,
    ProduceAck,
    ProduceRequest,
    unframe,
)


def _roundtrip(frame_bytes: bytes):
    length = int.from_bytes(frame_bytes[:4], "big")
    body = frame_bytes[4 : 4 + length]
    return unframe(body)


def test_produce_request_roundtrip():
    req = ProduceRequest(topic="orders", partition=2, key=b"k1", value=b"payload")
    opcode, payload = _roundtrip(req.encode())
    assert opcode == OpCode.PRODUCE
    decoded = ProduceRequest.decode(payload)
    assert decoded == req


def test_produce_request_null_key_roundtrip():
    req = ProduceRequest(topic="orders", partition=0, key=None, value=b"payload")
    _, payload = _roundtrip(req.encode())
    decoded = ProduceRequest.decode(payload)
    assert decoded.key is None


def test_produce_ack_roundtrip():
    ack = ProduceAck(offset=42)
    opcode, payload = _roundtrip(ack.encode())
    assert opcode == OpCode.PRODUCE_ACK
    assert ProduceAck.decode(payload).offset == 42


def test_fetch_request_roundtrip():
    req = FetchRequest(topic="orders", partition=1, offset=10, max_records=50)
    opcode, payload = _roundtrip(req.encode())
    assert opcode == OpCode.FETCH
    assert FetchRequest.decode(payload) == req


def test_fetch_response_roundtrip():
    records = [
        FetchedRecord(offset=0, timestamp_ms=100, key=b"k", value=b"v1"),
        FetchedRecord(offset=1, timestamp_ms=200, key=None, value=b"v2"),
    ]
    resp = FetchResponse(records=records)
    opcode, payload = _roundtrip(resp.encode())
    assert opcode == OpCode.FETCH_RESP
    decoded = FetchResponse.decode(payload)
    assert decoded.records == records


def test_error_response_roundtrip():
    err = ErrorResponse(message="No such partition")
    opcode, payload = _roundtrip(err.encode())
    assert opcode == OpCode.ERROR
    assert ErrorResponse.decode(payload).message == "No such partition"
