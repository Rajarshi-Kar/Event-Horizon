"""A from-scratch Raft consensus implementation used to elect the cluster
*controller* — the single broker responsible for assigning partition leaders,
detecting broker failures, and recording metadata changes.

This is deliberately the same algorithm KRaft (Kafka's post-ZooKeeper
controller quorum) is built on, implemented at a scale appropriate for a
solo-engineer learning project: an in-process, transport-agnostic state
machine. A real deployment would drive this over RPC; here `RaftCluster`
wires multiple `RaftNode`s together in-process so the algorithm's behavior
(elections, split votes, term advancement, log replication) can be exercised
and unit tested deterministically, without flaky timing or real sockets.

Implements the subset of Raft needed for leader election + a replicated
command log:
  - Randomized election timeouts to avoid split votes (Raft section 5.2)
  - RequestVote RPC with the "at least as up-to-date log" safety check
  - AppendEntries RPC used both as heartbeat and for log replication
  - Term numbers as a logical clock; nodes always defer to higher terms
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto


class RaftState(Enum):
    FOLLOWER = auto()
    CANDIDATE = auto()
    LEADER = auto()


@dataclass
class LogEntry:
    term: int
    command: dict


@dataclass
class RequestVoteArgs:
    term: int
    candidate_id: int
    last_log_index: int
    last_log_term: int


@dataclass
class RequestVoteResult:
    term: int
    vote_granted: bool


@dataclass
class AppendEntriesArgs:
    term: int
    leader_id: int
    prev_log_index: int
    prev_log_term: int
    entries: list[LogEntry]
    leader_commit: int


@dataclass
class AppendEntriesResult:
    term: int
    success: bool
    match_index: int = 0


class RaftNode:
    """One participant in a Raft cluster.

    `peers` holds every other node so this class can call into them directly
    (simulating RPC) — see `RaftCluster` for how peers are wired together.
    """

    def __init__(self, node_id: int, peer_ids: list[int], election_timeout_range: tuple[float, float] = (0.15, 0.3)):
        self.node_id = node_id
        self.peer_ids = peer_ids
        self.election_timeout_range = election_timeout_range

        self.current_term = 0
        self.voted_for: int | None = None
        self.log: list[LogEntry] = []
        self.state = RaftState.FOLLOWER
        self.commit_index = -1

        self.leader_id: int | None = None
        self.next_index: dict[int, int] = {}
        self.match_index: dict[int, int] = {}

        self._last_heartbeat = time.monotonic()
        self._election_timeout = self._random_timeout()
        self.peers: dict[int, "RaftNode"] = {}

    def _random_timeout(self) -> float:
        return random.uniform(*self.election_timeout_range)

    @property
    def last_log_index(self) -> int:
        return len(self.log) - 1

    @property
    def last_log_term(self) -> int:
        return self.log[-1].term if self.log else 0

    def is_election_timed_out(self) -> bool:
        return self.state != RaftState.LEADER and (time.monotonic() - self._last_heartbeat) >= self._election_timeout

    def _reset_election_timer(self) -> None:
        self._last_heartbeat = time.monotonic()
        self._election_timeout = self._random_timeout()

    def _step_down(self, term: int) -> None:
        self.current_term = term
        self.state = RaftState.FOLLOWER
        self.voted_for = None
        self.leader_id = None

    def start_election(self) -> None:
        """Transition to candidate, vote for self, and request votes from every peer."""
        self.current_term += 1
        self.state = RaftState.CANDIDATE
        self.voted_for = self.node_id
        self._reset_election_timer()

        votes = 1  # vote for self
        args = RequestVoteArgs(
            term=self.current_term,
            candidate_id=self.node_id,
            last_log_index=self.last_log_index,
            last_log_term=self.last_log_term,
        )
        for peer in self.peers.values():
            result = peer.handle_request_vote(args)
            if result.term > self.current_term:
                self._step_down(result.term)
                return
            if result.vote_granted:
                votes += 1

        majority = (len(self.peer_ids) + 1) // 2 + 1
        if votes >= majority and self.state == RaftState.CANDIDATE:
            self._become_leader()

    def _become_leader(self) -> None:
        self.state = RaftState.LEADER
        self.leader_id = self.node_id
        for peer_id in self.peer_ids:
            self.next_index[peer_id] = len(self.log)
            self.match_index[peer_id] = -1
        self.send_heartbeats()

    def handle_request_vote(self, args: RequestVoteArgs) -> RequestVoteResult:
        if args.term > self.current_term:
            self._step_down(args.term)

        if args.term < self.current_term:
            return RequestVoteResult(term=self.current_term, vote_granted=False)

        log_is_up_to_date = args.last_log_term > self.last_log_term or (
            args.last_log_term == self.last_log_term and args.last_log_index >= self.last_log_index
        )
        can_vote = self.voted_for in (None, args.candidate_id)

        if can_vote and log_is_up_to_date:
            self.voted_for = args.candidate_id
            self._reset_election_timer()
            return RequestVoteResult(term=self.current_term, vote_granted=True)
        return RequestVoteResult(term=self.current_term, vote_granted=False)

    def propose(self, command: dict) -> bool:
        """Leader-only: append a command to the local log and replicate it."""
        if self.state != RaftState.LEADER:
            return False
        self.log.append(LogEntry(term=self.current_term, command=command))
        self.send_heartbeats()
        return True

    def send_heartbeats(self) -> None:
        """Leader-only: replicate the log (or send an empty heartbeat) to every peer."""
        if self.state != RaftState.LEADER:
            return
        for peer_id, peer in self.peers.items():
            prev_index = self.next_index.get(peer_id, len(self.log)) - 1
            prev_term = self.log[prev_index].term if prev_index >= 0 else 0
            entries = self.log[prev_index + 1 :]
            args = AppendEntriesArgs(
                term=self.current_term,
                leader_id=self.node_id,
                prev_log_index=prev_index,
                prev_log_term=prev_term,
                entries=entries,
                leader_commit=self.commit_index,
            )
            result = peer.handle_append_entries(args)
            if result.term > self.current_term:
                self._step_down(result.term)
                return
            if result.success:
                self.match_index[peer_id] = result.match_index
                self.next_index[peer_id] = result.match_index + 1
            else:
                self.next_index[peer_id] = max(0, self.next_index.get(peer_id, 0) - 1)
        self._advance_commit_index()

    def _advance_commit_index(self) -> None:
        for index in range(len(self.log) - 1, self.commit_index, -1):
            if self.log[index].term != self.current_term:
                continue
            replicated = 1 + sum(1 for m in self.match_index.values() if m >= index)
            if replicated >= (len(self.peer_ids) + 1) // 2 + 1:
                self.commit_index = index
                break

    def handle_append_entries(self, args: AppendEntriesArgs) -> AppendEntriesResult:
        if args.term < self.current_term:
            return AppendEntriesResult(term=self.current_term, success=False)

        self._step_down(args.term) if args.term > self.current_term else None
        self.state = RaftState.FOLLOWER
        self.leader_id = args.leader_id
        self._reset_election_timer()

        if args.prev_log_index >= 0:
            if args.prev_log_index >= len(self.log) or self.log[args.prev_log_index].term != args.prev_log_term:
                return AppendEntriesResult(term=self.current_term, success=False)

        self.log = self.log[: args.prev_log_index + 1] + list(args.entries)
        if args.leader_commit > self.commit_index:
            self.commit_index = min(args.leader_commit, len(self.log) - 1)

        return AppendEntriesResult(term=self.current_term, success=True, match_index=len(self.log) - 1)

    def tick(self) -> None:
        """Called periodically by the driving event loop."""
        if self.state == RaftState.LEADER:
            self.send_heartbeats()
        elif self.is_election_timed_out():
            self.start_election()


class RaftCluster:
    """Wires a set of in-process RaftNodes together as each other's peers."""

    def __init__(self, node_ids: list[int]):
        self.nodes: dict[int, RaftNode] = {
            nid: RaftNode(nid, [other for other in node_ids if other != nid]) for nid in node_ids
        }
        for node in self.nodes.values():
            node.peers = {nid: n for nid, n in self.nodes.items() if nid != node.node_id}

    def leader(self) -> RaftNode | None:
        leaders = [n for n in self.nodes.values() if n.state == RaftState.LEADER]
        return leaders[0] if leaders else None

    def tick_all(self) -> None:
        for node in self.nodes.values():
            node.tick()
