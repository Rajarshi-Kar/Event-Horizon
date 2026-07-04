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


@pytest.fixture
def auth_headers(client: TestClient):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_login_succeeds_with_seeded_admin(client: TestClient):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "admin"
    assert body["access_token"]


def test_login_rejects_bad_password(client: TestClient):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401


def test_create_topic_requires_auth(client: TestClient):
    resp = client.post("/api/topics", json={"name": "orders", "num_partitions": 2, "replication_factor": 2})
    assert resp.status_code == 401


def test_create_and_get_topic(client: TestClient, auth_headers: dict):
    resp = client.post(
        "/api/topics",
        json={"name": "orders", "num_partitions": 2, "replication_factor": 2},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "orders"
    assert len(body["partitions"]) == 2

    resp = client.get("/api/topics/orders")
    assert resp.status_code == 200


def test_produce_and_consume_roundtrip(client: TestClient, auth_headers: dict):
    client.post(
        "/api/topics",
        json={"name": "orders", "num_partitions": 1, "replication_factor": 1},
        headers=auth_headers,
    )
    resp = client.post("/api/topics/orders/partitions/0/produce", json={"value": "hello world"})
    assert resp.status_code == 200
    assert resp.json()["offset"] == 0

    resp = client.get("/api/topics/orders/partitions/0/consume?offset=0")
    assert resp.status_code == 200
    records = resp.json()["records"]
    assert records[0]["value"] == "hello world"


def test_consumer_group_join_and_lag(client: TestClient, auth_headers: dict):
    client.post(
        "/api/topics",
        json={"name": "orders", "num_partitions": 2, "replication_factor": 1},
        headers=auth_headers,
    )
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


def test_delete_missing_topic_404(client: TestClient, auth_headers: dict):
    resp = client.delete("/api/topics/does-not-exist", headers=auth_headers)
    assert resp.status_code == 404


def test_cluster_controller_endpoint(client: TestClient):
    resp = client.get("/api/cluster/controller")
    assert resp.status_code == 200
    body = resp.json()
    assert body["controller_id"] in {1, 2, 3}
    assert len(body["nodes"]) == 3
