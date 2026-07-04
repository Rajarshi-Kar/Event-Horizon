import pytest
from fastapi.testclient import TestClient

import app.api.deps as deps
from app.broker.core import Broker
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_broker = Broker(broker_id=1, data_dir=tmp_path, cluster_broker_ids=[1, 2, 3])
    monkeypatch.setattr(deps, "_broker", test_broker)
    return TestClient(app)


def test_create_and_get_topic(client: TestClient):
    resp = client.post("/api/topics", json={"name": "orders", "num_partitions": 2, "replication_factor": 2})
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "orders"
    assert len(body["partitions"]) == 2

    resp = client.get("/api/topics/orders")
    assert resp.status_code == 200


def test_produce_and_consume_roundtrip(client: TestClient):
    client.post("/api/topics", json={"name": "orders", "num_partitions": 1, "replication_factor": 1})
    resp = client.post("/api/topics/orders/partitions/0/produce", json={"value": "hello world"})
    assert resp.status_code == 200
    assert resp.json()["offset"] == 0

    resp = client.get("/api/topics/orders/partitions/0/consume?offset=0")
    assert resp.status_code == 200
    records = resp.json()["records"]
    assert records[0]["value"] == "hello world"


def test_consumer_group_join_and_lag(client: TestClient):
    client.post("/api/topics", json={"name": "orders", "num_partitions": 2, "replication_factor": 1})
    resp = client.post(
        "/api/consumer-groups/g1/join?topic=orders", json={"member_id": "consumer-a"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["members"] == ["consumer-a"]
    assert set(body["assignment"]["consumer-a"]) == {0, 1}


def test_dashboard_summary(client: TestClient):
    resp = client.get("/api/dashboard/summary")
    assert resp.status_code == 200
    assert "active_brokers" in resp.json()


def test_delete_missing_topic_404(client: TestClient):
    resp = client.delete("/api/topics/does-not-exist")
    assert resp.status_code == 404
