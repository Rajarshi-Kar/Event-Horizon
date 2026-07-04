import asyncio

import pytest

from app.broker.core import Broker
from app.network.client import BrokerTcpClient
from app.network.server import BrokerTcpServer


@pytest.mark.asyncio
async def test_tcp_produce_and_fetch_roundtrip(tmp_path):
    broker = Broker(broker_id=1, data_dir=tmp_path, cluster_broker_ids=[1])
    broker.create_topic("orders", num_partitions=1, replication_factor=1, retention_ms=1000)

    server = BrokerTcpServer(broker, host="127.0.0.1", port=0)
    await server.start()
    assert server._server is not None
    port = server._server.sockets[0].getsockname()[1]

    client = BrokerTcpClient("127.0.0.1", port)
    await client.connect()
    try:
        offset = await client.produce("orders", 0, b"hello over tcp", key=b"k1")
        assert offset == 0

        records = await client.fetch("orders", 0, offset=0)
        assert len(records) == 1
        assert records[0].value == b"hello over tcp"
        assert records[0].key == b"k1"
    finally:
        await client.close()
        await server.stop()


@pytest.mark.asyncio
async def test_tcp_fetch_unknown_partition_returns_error(tmp_path):
    broker = Broker(broker_id=1, data_dir=tmp_path, cluster_broker_ids=[1])

    server = BrokerTcpServer(broker, host="127.0.0.1", port=0)
    await server.start()
    port = server._server.sockets[0].getsockname()[1]

    client = BrokerTcpClient("127.0.0.1", port)
    await client.connect()
    try:
        with pytest.raises(RuntimeError):
            await client.fetch("does-not-exist", 0, offset=0)
    finally:
        await client.close()
        await server.stop()
