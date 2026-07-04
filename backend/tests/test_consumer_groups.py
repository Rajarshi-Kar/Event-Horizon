from app.consumer.group import ConsumerGroup


def test_join_assigns_partitions_evenly():
    group = ConsumerGroup(group_id="g1", topic="orders", num_partitions=4)
    group.join("consumer-a")
    group.join("consumer-b")
    assert group.generation_id == 2
    assert set(group.assignment["consumer-a"] + group.assignment["consumer-b"]) == {0, 1, 2, 3}


def test_leave_triggers_rebalance():
    group = ConsumerGroup(group_id="g1", topic="orders", num_partitions=2)
    group.join("a")
    group.join("b")
    gen_before = group.generation_id
    group.leave("b")
    assert group.generation_id == gen_before + 1
    assert group.assignment["a"] == [0, 1]


def test_commit_and_lag():
    group = ConsumerGroup(group_id="g1", topic="orders", num_partitions=1)
    group.commit(0, 5)
    assert group.lag(0, high_water_mark=10) == 5
    assert group.lag(0, high_water_mark=5) == 0
