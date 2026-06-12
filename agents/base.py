"""
Base agent class with algebraic communication interface.
Every agent is a deterministic state machine that processes
algebraic expressions according to its role-specific rules.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from core.types import AgentRole, AgentState, Priority, TaskSpec
from core.algebra import Expression, C
from core.registry import Registry
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard
from rules.engine import RuleEngine


class BaseAgent(ABC):
    """
    Abstract base for all swarm agents.

    Each agent:
    1. Has a deterministic rule engine
    2. Communicates via algebraic expressions only
    3. Reads/writes to the shared blackboard
    4. Processes messages in priority order
    5. Reports results back through the channel
    """

    def __init__(
        self,
        agent_id: str,
        role: AgentRole,
        channel: Channel,
        blackboard: Blackboard,
    ):
        self.agent_id = agent_id
        self.role = role
        self.channel = channel
        self.blackboard = blackboard
        self.state = AgentState(agent_id=agent_id, role=role)
        self.rule_engine = RuleEngine()
        self._context: Dict[str, Any] = {}

        # Register with channel and registry
        self.channel.register(self.agent_id)
        Registry.get().register_agent(self.agent_id, self, role)

        # Subscribe to relevant message types
        self._setup_subscriptions()

    def _setup_subscriptions(self):
        """Override to subscribe to specific message types."""
        self.channel.subscribe(self.agent_id, MessageType.SIGNAL)

    # ─── Core Processing Loop ────────────────────────

    def step(self) -> List[AlgebraicMessage]:
        """
        Execute one processing step:
        1. Read next message
        2. Apply rules to the expression
        3. Domain-specific processing
        4. Generate response messages

        Returns list of outgoing messages.
        """
        self.state.step_counter += 1
        outgoing: List[AlgebraicMessage] = []

        msg = self.channel.receive(self.agent_id)
        if msg is None:
            return outgoing

        self.state.status = "processing"
        self.state.current_task = msg.message_id

        try:
            # Phase 1: Apply algebraic rules to the expression
            processed_expr, applied_rules = self.rule_engine.evaluate(
                msg.expression, self._context, self.role
            )

            # Phase 2: Domain-specific processing
            result_expr, result_data = self.process(
                msg, processed_expr, applied_rules
            )

            # Phase 3: Write results to blackboard
            if result_data is not None:
                bb_key = f"{self.agent_id}.{self.state.step_counter}"
                self.blackboard.write(
                    key=bb_key,
                    value=result_data,
                    expression=result_expr,
                    author=self.agent_id,
                    step=self.state.step_counter,
                )

            # Phase 4: Generate response messages
            responses = self.generate_responses(msg, result_expr, result_data)
            for resp in responses:
                self.channel.send(resp)
                outgoing.append(resp)

            self.state.completed_tasks.append(msg.message_id)

        except Exception as e:
            error_msg = f"Error in {self.agent_id}: {str(e)}"
            self.state.error_log.append(error_msg)

            # Send error signal
            error_expr = C.state("error").bind(
                agent=self.agent_id,
                error=str(e),
                original=msg.expression.serialize()
            )
            error_signal = AlgebraicMessage.create(
                msg_type=MessageType.SIGNAL,
                sender=self.agent_id,
                receiver="role:orchestrator",
                expression=error_expr,
                priority=Priority.HIGH,
                in_reply_to=msg.message_id,
                step=self.state.step_counter,
            )
            self.channel.send(error_signal)
            outgoing.append(error_signal)

        self.state.status = "idle"
        self.state.current_task = None
        return outgoing

    # ─── Abstract Methods ────────────────────────────

    @abstractmethod
    def process(
        self,
        message: AlgebraicMessage,
        processed_expr: Expression,
        applied_rules: list,
    ) -> Tuple[Expression, Optional[Any]]:
        """
        Domain-specific processing logic.
        Returns (result_expression, result_data).
        """
        ...

    @abstractmethod
    def generate_responses(
        self,
        original: AlgebraicMessage,
        result_expr: Expression,
        result_data: Any,
    ) -> List[AlgebraicMessage]:
        """Generate response messages after processing."""
        ...

    # ─── Utility Methods ─────────────────────────────

    def send(
        self, receiver: str, expression: Expression,
        msg_type: MessageType = MessageType.RESULT,
        priority: Priority = Priority.MEDIUM,
        in_reply_to: Optional[str] = None,
        payload: Optional[Dict[str, str]] = None,
    ) -> AlgebraicMessage:
        """Convenience method to send a message."""
        msg = AlgebraicMessage.create(
            msg_type=msg_type,
            sender=self.agent_id,
            receiver=receiver,
            expression=expression,
            priority=priority,
            in_reply_to=in_reply_to,
            step=self.state.step_counter,
            payload=payload,
        )
        self.channel.send(msg)
        return msg

    def read_blackboard(self, key: str) -> Optional[Any]:
        entry = self.blackboard.read(key)
        return entry.value if entry else None

    def update_context(self, **kwargs):
        self._context.update(kwargs)
