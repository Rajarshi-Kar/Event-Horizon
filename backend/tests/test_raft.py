from app.consensus.raft import RaftCluster, RaftState


def _elect(cluster: RaftCluster, candidate_id: int = 1):
    cluster.nodes[candidate_id].start_election()


def test_single_candidate_wins_election():
    cluster = RaftCluster([1, 2, 3])
    _elect(cluster, 1)

    leader = cluster.leader()
    assert leader is not None
    assert leader.node_id == 1
    assert cluster.nodes[2].state == RaftState.FOLLOWER
    assert cluster.nodes[3].state == RaftState.FOLLOWER
    assert cluster.nodes[2].current_term == leader.current_term


def test_only_one_leader_per_term():
    cluster = RaftCluster([1, 2, 3, 4, 5])
    _elect(cluster, 1)
    leaders = [n for n in cluster.nodes.values() if n.state == RaftState.LEADER]
    assert len(leaders) == 1


def test_higher_term_candidate_preempts_stale_leader():
    cluster = RaftCluster([1, 2, 3])
    _elect(cluster, 1)
    first_term = cluster.nodes[1].current_term

    # Node 2 starts a new election (e.g. after missing heartbeats) with a higher term.
    cluster.nodes[2].start_election()
    assert cluster.nodes[2].current_term > first_term
    assert cluster.leader().node_id == 2
    assert cluster.nodes[1].state == RaftState.FOLLOWER


def test_propose_replicates_log_to_majority():
    cluster = RaftCluster([1, 2, 3])
    _elect(cluster, 1)
    leader = cluster.leader()

    accepted = leader.propose({"type": "assign_partition_leader", "topic": "orders", "partition": 0, "leader": 2})
    assert accepted
    assert leader.commit_index == 0
    for node in cluster.nodes.values():
        assert node.log[0].command["leader"] == 2


def test_follower_cannot_propose():
    cluster = RaftCluster([1, 2, 3])
    _elect(cluster, 1)
    follower = cluster.nodes[2]
    assert follower.propose({"type": "noop"}) is False


def test_vote_denied_for_stale_log():
    cluster = RaftCluster([1, 2, 3])
    _elect(cluster, 1)
    leader = cluster.nodes[1]
    leader.propose({"type": "op"})

    # Node 3 tries to become leader with a term bump but an empty (stale) log.
    from app.consensus.raft import RequestVoteArgs

    stale_args = RequestVoteArgs(term=leader.current_term + 1, candidate_id=3, last_log_index=-1, last_log_term=0)
    result = cluster.nodes[1].handle_request_vote(stale_args)
    assert result.vote_granted is False
