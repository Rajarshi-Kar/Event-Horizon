from __future__ import annotations

from app.consumer.group import ConsumerGroup


class ConsumerGroupManager:
    def __init__(self) -> None:
        self._groups: dict[str, ConsumerGroup] = {}

    def get_or_create(self, group_id: str, topic: str, num_partitions: int) -> ConsumerGroup:
        group = self._groups.get(group_id)
        if group is None:
            group = ConsumerGroup(group_id=group_id, topic=topic, num_partitions=num_partitions)
            self._groups[group_id] = group
        return group

    def get(self, group_id: str) -> ConsumerGroup | None:
        return self._groups.get(group_id)

    def list_groups(self) -> list[ConsumerGroup]:
        return list(self._groups.values())
