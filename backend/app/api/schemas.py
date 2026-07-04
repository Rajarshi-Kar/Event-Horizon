from __future__ import annotations

from pydantic import BaseModel, Field


class CreateTopicRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    num_partitions: int = Field(default=3, ge=1, le=1000)
    replication_factor: int = Field(default=1, ge=1, le=16)
    retention_ms: int = Field(default=7 * 24 * 60 * 60 * 1000, ge=1000)


class PartitionView(BaseModel):
    partition_id: int
    leader: int
    replicas: list[int]
    isr: list[int]
    high_water_mark: int


class TopicView(BaseModel):
    name: str
    replication_factor: int
    retention_ms: int
    partitions: list[PartitionView]


class ProduceRequest(BaseModel):
    partition: int | None = None
    key: str | None = None
    value: str


class ProduceResponse(BaseModel):
    partition: int
    offset: int


class RecordView(BaseModel):
    offset: int
    timestamp_ms: int
    key: str | None
    value: str


class ConsumeResponse(BaseModel):
    records: list[RecordView]
    next_offset: int
    high_water_mark: int


class ConsumerGroupJoinRequest(BaseModel):
    member_id: str


class ConsumerGroupView(BaseModel):
    group_id: str
    topic: str
    generation_id: int
    members: list[str]
    assignment: dict[str, list[int]]
    lag_by_partition: dict[int, int]


class BrokerView(BaseModel):
    broker_id: int
    host: str
    port: int
    alive: bool
    started_at_ms: int
