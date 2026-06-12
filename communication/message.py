"""
Messages between agents are algebraic expressions with metadata.
No natural language — pure symbolic communication.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from core.types import Priority, AgentRole, deterministic_id
from core.algebra import Expression
from enum import Enum, auto


class MessageType(Enum):
    DIRECTIVE = auto()     # Goal/task assignment from orchestrator
    QUERY = auto()         # Request for information
    RESPONSE = auto()      # Answer to a query
    RESULT = auto()        # Completed work product
    SIGNAL = auto()        # State change notification
    CONSTRAINT = auto()    # New constraint propagation
    FEEDBACK = auto()      # Validation feedback


@dataclass(frozen=True)
class AlgebraicMessage:
    """
    The fundamental inter-agent communication unit.
    Every message IS an algebraic expression plus routing metadata.
    """
    message_id: str
    msg_type: MessageType
    sender: str             # Agent ID
    receiver: str           # Agent ID or role name
    expression: Expression  # The actual content
    priority: Priority = Priority.MEDIUM
    in_reply_to: Optional[str] = None
    step: int = 0
    payload: Tuple[Tuple[str, str], ...] = ()  # Additional deterministic data

    @staticmethod
    def create(
        msg_type: MessageType,
        sender: str,
        receiver: str,
        expression: Expression,
        priority: Priority = Priority.MEDIUM,
        in_reply_to: Optional[str] = None,
        step: int = 0,
        payload: Optional[Dict[str, str]] = None,
    ) -> AlgebraicMessage:
        msg_id = deterministic_id(
            "msg",
            sender,
            receiver,
            expression.serialize(),
            str(step),
            msg_type.name
        )
        return AlgebraicMessage(
            message_id=msg_id,
            msg_type=msg_type,
            sender=sender,
            receiver=receiver,
            expression=expression,
            priority=priority,
            in_reply_to=in_reply_to,
            step=step,
            payload=tuple(sorted((payload or {}).items())),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.message_id,
            "type": self.msg_type.name,
            "from": self.sender,
            "to": self.receiver,
            "expr": self.expression.serialize(),
            "priority": self.priority.name,
            "reply_to": self.in_reply_to,
            "step": self.step,
            "payload": dict(self.payload),
        }

    def __repr__(self) -> str:
        return (
            f"[{self.msg_type.name}] {self.sender}→{self.receiver}: "
            f"{self.expression.serialize()}"
        )
