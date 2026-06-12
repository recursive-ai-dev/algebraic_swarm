"""
Deterministic message channel with priority queue.
No async, no threads — pure sequential processing for reproducibility.
"""

from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Set
from communication.message import AlgebraicMessage, MessageType
from core.types import Priority
import heapq


@dataclass
class MessageQueue:
    """Priority-based deterministic message queue."""
    _heap: List[tuple] = field(default_factory=list)
    _counter: int = 0  # Tiebreaker for determinism

    def push(self, msg: AlgebraicMessage):
        entry = (msg.priority.value, self._counter, msg)
        heapq.heappush(self._heap, entry)
        self._counter += 1

    def pop(self) -> Optional[AlgebraicMessage]:
        if self._heap:
            _, _, msg = heapq.heappop(self._heap)
            return msg
        return None

    def peek(self) -> Optional[AlgebraicMessage]:
        if self._heap:
            return self._heap[0][2]
        return None

    @property
    def empty(self) -> bool:
        return len(self._heap) == 0

    def __len__(self) -> int:
        return len(self._heap)


class Channel:
    """
    Central message routing channel.
    Maintains per-agent inboxes and a global log for deterministic replay.
    """

    def __init__(self):
        self._inboxes: Dict[str, MessageQueue] = {}
        self._global_log: List[AlgebraicMessage] = []
        self._subscribers: Dict[MessageType, List[str]] = {
            mt: [] for mt in MessageType
        }

    def register(self, agent_id: str):
        """Register an agent's inbox."""
        if agent_id not in self._inboxes:
            self._inboxes[agent_id] = MessageQueue()

    def subscribe(self, agent_id: str, msg_type: MessageType):
        """Subscribe to broadcast messages of a given type."""
        if agent_id not in self._subscribers[msg_type]:
            self._subscribers[msg_type].append(agent_id)

    def send(self, msg: AlgebraicMessage):
        """Route a message to the receiver's inbox."""
        self._global_log.append(msg)

        # Direct routing
        if msg.receiver in self._inboxes:
            self._inboxes[msg.receiver].push(msg)
        # Role-based broadcast
        elif msg.receiver.startswith("role:"):
            role_name = msg.receiver[5:]
            for aid, _ in self._inboxes.items():
                # Agents whose ID contains the role name (convention)
                if role_name in aid:
                    self._inboxes[aid].push(msg)

        # Type-based subscribers
        for sub_id in self._subscribers.get(msg.msg_type, []):
            if sub_id != msg.sender and sub_id != msg.receiver:
                if sub_id in self._inboxes:
                    self._inboxes[sub_id].push(msg)

    def receive(self, agent_id: str) -> Optional[AlgebraicMessage]:
        """Pop the highest-priority message from an agent's inbox."""
        inbox = self._inboxes.get(agent_id)
        if inbox and not inbox.empty:
            return inbox.pop()
        return None

    def peek(self, agent_id: str) -> Optional[AlgebraicMessage]:
        inbox = self._inboxes.get(agent_id)
        if inbox:
            return inbox.peek()
        return None

    def has_messages(self, agent_id: str) -> bool:
        inbox = self._inboxes.get(agent_id)
        return inbox is not None and not inbox.empty

    def pending_count(self, agent_id: str) -> int:
        inbox = self._inboxes.get(agent_id)
        return len(inbox) if inbox else 0

    def get_log(self) -> List[AlgebraicMessage]:
        return list(self._global_log)

    def get_log_for(self, agent_id: str) -> List[AlgebraicMessage]:
        return [
            m for m in self._global_log
            if m.sender == agent_id or m.receiver == agent_id
        ]
