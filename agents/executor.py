"""
Executor Agent — performs domain-specific actions.
Maps algebraic action expressions to concrete operations.
"""

from __future__ import annotations
from typing import Any, Callable, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, ConceptCategory, Priority
from core.algebra import Expression, C
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class ExecutorAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard,
                 agent_id: str = "executor_0"):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.EXECUTOR,
            channel=channel,
            blackboard=blackboard,
        )
        self._handlers: Dict[str, Callable[[Expression, Dict], Any]] = {}
        self._executor_tasks: Dict[str, str] = {}
        self._register_default_handlers()

    def _setup_subscriptions(self):
        # Executor receives DIRECTIVE messages directly from orchestrator
        # No subscription needed - messages are sent directly to executor_0
        pass

    def _register_default_handlers(self):
        self._handlers["execute"] = self._handle_execute
        self._handlers["execute_step"] = self._handle_execute_step
        self._handlers["gather"] = self._handle_gather
        self._handlers["transform"] = self._handle_transform
        self._handlers["compute"] = self._handle_compute
        self._handlers["check_constraint"] = self._handle_constraint_check
        self._handlers["verify_goal"] = self._handle_verify_goal

    def register_handler(self, action_name: str,
                         handler: Callable[[Expression, Dict], Any]):
        self._handlers[action_name] = handler

    def _handle_execute(self, expr: Expression, ctx: Dict) -> Any:
        return {"status": "executed", "expression": expr.serialize()}

    def _handle_execute_step(self, expr: Expression, ctx: Dict) -> Any:
        atoms = expr.atoms()
        return {
            "status": "step_executed",
            "atoms_processed": [a.name for a in atoms],
        }

    def _handle_gather(self, expr: Expression, ctx: Dict) -> Any:
        entities = [a for a in expr.atoms()
                    if a.category == ConceptCategory.ENTITY]
        gathered = {}
        for e in entities:
            bb_data = self.read_blackboard(e.name)
            gathered[e.name] = bb_data if bb_data else f"gathered:{e.name}"
        return {"status": "gathered", "data": gathered}

    def _handle_transform(self, expr: Expression, ctx: Dict) -> Any:
        return {"status": "transformed", "expression": expr.serialize()}

    def _handle_compute(self, expr: Expression, ctx: Dict) -> Any:
        return {"status": "computed", "expression": expr.serialize()}

    def _handle_constraint_check(self, expr: Expression, ctx: Dict) -> Any:
        atoms = expr.atoms()
        constraints = [a.name for a in atoms
                       if a.category == ConceptCategory.CONSTRAINT]
        return {"status": "constraint_checked", "constraints": constraints}

    def _handle_verify_goal(self, expr: Expression, ctx: Dict) -> Any:
        atoms = expr.atoms()
        goals = [a.name for a in atoms if a.category == ConceptCategory.GOAL]
        return {"status": "goal_verified", "goals": goals}

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """Execute actions by matching to registered handlers."""
        atoms = processed_expr.atoms()
        action_atoms = [a for a in atoms if a.category == ConceptCategory.ACTION]

        step_name = dict(message.payload).get("step_name") if message.payload else None

        results = {}
        for action in action_atoms:
            handler = self._handlers.get(action.name)
            if handler:
                result = handler(processed_expr, self._context)
                results[action.name] = result

        # Execute the step_name handler (the actual action to perform)
        if step_name and step_name in self._handlers:
            result = self._handlers[step_name](processed_expr, self._context)
            results[step_name] = result

        # Build result expression
        if results:
            result_expr = C.state("execution_complete").bind(
                actions=",".join(results.keys()),
                count=str(len(results)),
                step=step_name if step_name else None
            )
        else:
            result_expr = C.state("no_handlers").bind(
                msg="no_action_handlers_matched"
            )

        return result_expr, results

    def generate_responses(
        self, original: AlgebraicMessage, result_expr: Expression,
        result_data: Any
    ) -> List[AlgebraicMessage]:
        responses = []

        responses.append(AlgebraicMessage.create(
            msg_type=MessageType.RESULT,
            sender=self.agent_id,
            receiver="orchestrator_0",
            expression=result_expr,
            priority=original.priority,
            in_reply_to=original.message_id,
            step=self.state.step_counter,
            payload=dict(original.payload),
        ))

        return responses
