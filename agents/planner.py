"""
Planner Agent — decomposes goals into ordered action sequences.
Uses algebraic composition to build execution plans.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, ConceptCategory, Priority
from core.algebra import Expression, C, Operator
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class PlannerAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard,
                 agent_id: str = "planner_0"):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.PLANNER,
            channel=channel,
            blackboard=blackboard,
        )

    def _setup_subscriptions(self):
        super()._setup_subscriptions()

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """
        Create an execution plan from the goal expression.
        Plans are ordered sequences of algebraic sub-expressions.
        """
        atoms = processed_expr.atoms()
        actions = [a for a in atoms if a.category == ConceptCategory.ACTION]
        goals = [a for a in atoms if a.category == ConceptCategory.GOAL]
        constraints = [a for a in atoms if a.category == ConceptCategory.CONSTRAINT]
        entities = [a for a in atoms if a.category == ConceptCategory.ENTITY]

        # Build plan steps
        plan_steps = []

        # Step 1: Gather requirements
        if entities:
            gather_expr = C.action("gather")
            entity_union = Expression.wrap(entities[0])
            for e in entities[1:]:
                entity_union = entity_union.union(Expression.wrap(e))
            plan_steps.append(
                ("gather", gather_expr.compose(entity_union))
            )

        # Step 2: Apply constraints as guards
        if constraints:
            for c in constraints:
                guard_expr = C.action("check_constraint").compose(
                    Expression.wrap(c)
                )
                plan_steps.append(("constraint_check", guard_expr))

        # Step 3: Execute actions in order
        for a in actions:
            if a.name not in ("plan", "analyze", "validate", "synthesize"):
                exec_step = C.action("execute_step").compose(
                    Expression.wrap(a)
                )
                plan_steps.append(("execute", exec_step))

        # Step 4: Validate results
        if goals:
            goal_union = Expression.wrap(goals[0])
            for g in goals[1:]:
                goal_union = goal_union.union(Expression.wrap(g))
            validate_step = C.action("verify_goal").compose(goal_union)
            plan_steps.append(("validate", validate_step))

        # Build the complete plan expression
        plan_data = {
            "steps": [(name, expr.serialize()) for name, expr in plan_steps],
            "total_steps": len(plan_steps),
            "constraints": [c.name for c in constraints],
        }

        if plan_steps:
            plan_expr = plan_steps[0][1]
            for _, step_expr in plan_steps[1:]:
                plan_expr = plan_expr.compose(step_expr)
        else:
            plan_expr = C.state("empty_plan")

        plan_expr = C.state("plan_ready").compose(plan_expr).bind(
            steps=str(len(plan_steps))
        )

        return plan_expr, plan_data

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
