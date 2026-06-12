"""
The Orchestrator Agent — the brain of the swarm.

Responsibilities:
1. Decompose high-level goals into algebraic sub-expressions
2. Assign sub-tasks to appropriate agents based on concept categories
3. Track progress and handle failures
4. Synthesize final results
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, Priority, TaskSpec, deterministic_id, ConceptCategory
from core.algebra import Expression, C, AlgebraLaws
from core.registry import Registry
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class OrchestratorAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard):
        super().__init__(
            agent_id="orchestrator_0",
            role=AgentRole.ORCHESTRATOR,
            channel=channel,
            blackboard=blackboard,
        )
        self._task_registry: Dict[str, TaskSpec] = {}
        self._pending_subtasks: Dict[str, List[str]] = {}  # parent -> [child IDs]
        self._completed_subtasks: Dict[str, List[Tuple[str, Expression]]] = {}
        self._goal_stack: List[Expression] = []

    def _setup_subscriptions(self):
        super()._setup_subscriptions()
        self.channel.subscribe(self.agent_id, MessageType.RESULT)
        self.channel.subscribe(self.agent_id, MessageType.FEEDBACK)

    def set_goal(self, goal_expression: Expression):
        """Set the main swarm goal. Entry point for the system."""
        self._goal_stack.append(goal_expression)
        decomposed = self._decompose_goal(goal_expression)

        for sub_expr, target_role in decomposed:
            self._dispatch_subtask(goal_expression, sub_expr, target_role)

    def _decompose_goal(
        self, goal: Expression
    ) -> List[Tuple[Expression, AgentRole]]:
        """
        Decompose a goal expression into role-targeted sub-expressions.
        Uses the concept algebra structure to determine decomposition.
        """
        subtasks = []
        categories = goal.categories()
        atoms = goal.atoms()

        # Determine pipeline based on what concepts are present
        has_analysis = any(
            a.category in (ConceptCategory.ENTITY, ConceptCategory.RELATION)
            for a in atoms
        )
        has_action = any(
            a.category == ConceptCategory.ACTION for a in atoms
        )
        has_constraint = any(
            a.category == ConceptCategory.CONSTRAINT for a in atoms
        )

        # Phase 1: Analysis (if there are entities/relations to understand)
        if has_analysis:
            analysis_atoms = [
                a for a in atoms
                if a.category in (
                    ConceptCategory.ENTITY, ConceptCategory.RELATION,
                    ConceptCategory.PROPERTY
                )
            ]
            if analysis_atoms:
                analysis_expr = Expression.wrap(analysis_atoms[0])
                for a in analysis_atoms[1:]:
                    analysis_expr = analysis_expr.union(Expression.wrap(a))
                analysis_expr = C.action("analyze").compose(analysis_expr)
                subtasks.append((analysis_expr, AgentRole.ANALYST))

        # Phase 2: Planning (always needed for goal decomposition)
        plan_expr = C.action("plan").compose(goal)
        subtasks.append((plan_expr, AgentRole.PLANNER))

        # Phase 3: Execution is handled by planner's output
        # The planner creates plan steps which are dispatched to executor

        # Phase 4: Validation (if there are constraints)
        if has_constraint:
            constraint_atoms = [
                a for a in atoms if a.category == ConceptCategory.CONSTRAINT
            ]
            if constraint_atoms:
                val_expr = Expression.wrap(constraint_atoms[0])
                for a in constraint_atoms[1:]:
                    val_expr = val_expr.union(Expression.wrap(a))
                val_expr = C.action("validate").compose(val_expr)
                subtasks.append((val_expr, AgentRole.VALIDATOR))
        else:
            # Always validate
            val_expr = C.action("validate").compose(
                C.entity("result").bind(goal=goal.serialize())
            )
            subtasks.append((val_expr, AgentRole.VALIDATOR))

        # Phase 5: Synthesis is triggered after all subtasks complete
        # (handled in generate_responses)

        return subtasks

    def _dispatch_subtask(
        self, parent_goal: Expression, sub_expr: Expression,
        target_role: AgentRole
    ):
        """Create and send a subtask to the appropriate agent."""
        registry = Registry.get()
        agents = registry.get_agents_by_role(target_role)

        if not agents:
            self.state.error_log.append(
                f"No agents for role {target_role.value}"
            )
            return

        # Deterministic agent selection: first available
        target_agent = agents[0]
        task_id = deterministic_id(
            "task",
            parent_goal.serialize(),
            sub_expr.serialize(),
            target_role.value
        )

        task = TaskSpec(
            task_id=task_id,
            goal_expression=sub_expr.serialize(),
            parent_task_id=parent_goal.serialize()[:32],
            priority=Priority.MEDIUM,
        )
        self._task_registry[task_id] = task

        parent_key = parent_goal.serialize()[:32]
        if parent_key not in self._pending_subtasks:
            self._pending_subtasks[parent_key] = []
        self._pending_subtasks[parent_key].append(task_id)

        msg = AlgebraicMessage.create(
            msg_type=MessageType.DIRECTIVE,
            sender=self.agent_id,
            receiver=target_agent.agent_id,
            expression=sub_expr,
            priority=Priority.MEDIUM,
            step=self.state.step_counter,
            payload={"task_id": task_id},
        )
        self.channel.send(msg)

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """Process incoming results and signals."""

        if message.msg_type == MessageType.RESULT:
            task_id = dict(message.payload).get("task_id") if message.payload else None
            plan_parent = dict(message.payload).get("plan_parent")

            if plan_parent:
                # This is an executor task result - track under plan_parent
                parent_key = plan_parent
                if parent_key in self._pending_subtasks:
                    children = self._pending_subtasks[parent_key]
                    if task_id in children:
                        children.remove(task_id)
                if parent_key not in self._completed_subtasks:
                    self._completed_subtasks[parent_key] = []
                self._completed_subtasks[parent_key].append(
                    (message.sender, processed_expr)
                )
            elif task_id:
                # This is an initial task result - find parent and track
                for pk, children in self._pending_subtasks.items():
                    if task_id in children:
                        children.remove(task_id)
                        if pk not in self._completed_subtasks:
                            self._completed_subtasks[pk] = []
                        self._completed_subtasks[pk].append(
                            (message.sender, processed_expr)
                        )
                        break

            status_expr = C.state("subtask_complete").bind(
                sender=message.sender,
            )
            return status_expr, {"processed_expr": processed_expr}

        elif message.msg_type == MessageType.SIGNAL:
            return processed_expr, {"signal": message.expression.serialize()}

        return processed_expr, None

    def _dispatch_plan_steps(
        self, plan_data: Any, goal_key: str
    ) -> List[AlgebraicMessage]:
        """Dispatch plan steps to executor after planner completes."""
        responses = []
        registry = Registry.get()
        executors = registry.get_agents_by_role(AgentRole.EXECUTOR)

        if not executors:
            return responses

        steps = plan_data.get("steps", []) if plan_data else []

        # Register plan steps as pending under the goal key
        if goal_key not in self._pending_subtasks:
            self._pending_subtasks[goal_key] = []

        for step_name, step_expr_str in steps:
            exec_expr = C.action("execute").compose(
                Expression.atom(step_name, ConceptCategory.ACTION)
            )
            task_id = deterministic_id(
                "exec_task",
                goal_key,
                step_name,
                str(len(responses))
            )

            self._pending_subtasks[goal_key].append(task_id)

            msg = AlgebraicMessage.create(
                msg_type=MessageType.DIRECTIVE,
                sender=self.agent_id,
                receiver=executors[0].agent_id,
                expression=exec_expr,
                priority=Priority.MEDIUM,
                step=self.state.step_counter,
                payload={"task_id": task_id, "step_name": step_name, "plan_parent": goal_key},
            )
            responses.append(msg)

        return responses

    def generate_responses(
        self, original: AlgebraicMessage, result_expr: Expression,
        result_data: Any
    ) -> List[AlgebraicMessage]:
        """Generate follow-up directives if needed."""
        responses = []

        # Handle planner results - dispatch plan steps to executor
        if original.sender == "planner_0":
            for key in self.blackboard.keys():
                if key.startswith("planner_0."):
                    entry = self.blackboard.read(key)
                    if entry and entry.value and "steps" in entry.value:
                        plan_data = entry.value
                        # Find the parent goal key from pending subtasks
                        for goal_key, task_ids in list(self._pending_subtasks.items()):
                            if any(task_ids):
                                responses.extend(
                                    self._dispatch_plan_steps(plan_data, goal_key)
                                )
                        break

        # Handle validation feedback - retry or report failure
        if original.msg_type == MessageType.FEEDBACK and result_data:
            all_valid = all(
                r.get("valid", True) if isinstance(r, dict) else True
                for r in result_data.values()
            )
            if not all_valid:
                error_expr = C.state("validation_failed").compose(
                    result_expr
                )
                registry = Registry.get()
                planners = registry.get_agents_by_role(AgentRole.PLANNER)
                if planners:
                    responses.append(AlgebraicMessage.create(
                        msg_type=MessageType.CONSTRAINT,
                        sender=self.agent_id,
                        receiver=planners[0].agent_id,
                        expression=error_expr,
                        priority=Priority.HIGH,
                        step=self.state.step_counter,
                    ))

        # Check if all subtasks for any goal are complete
        for parent_key in list(self._pending_subtasks.keys()):
            if not self._pending_subtasks[parent_key]:
                completed = self._completed_subtasks.get(parent_key, [])

                if completed:
                    parts = [expr for _, expr in completed]
                    synth_input = parts[0]
                    for p in parts[1:]:
                        synth_input = synth_input.union(p)

                    synth_expr = C.action("finalize").compose(synth_input)

                    registry = Registry.get()
                    synthesizers = registry.get_agents_by_role(
                        AgentRole.SYNTHESIZER
                    )
                    if synthesizers:
                        msg = AlgebraicMessage.create(
                            msg_type=MessageType.DIRECTIVE,
                            sender=self.agent_id,
                            receiver=synthesizers[0].agent_id,
                            expression=synth_expr,
                            priority=Priority.HIGH,
                            step=self.state.step_counter,
                        )
                        responses.append(msg)

                del self._pending_subtasks[parent_key]

        return responses

    def get_status(self) -> Dict[str, Any]:
        return {
            "agent": self.state.snapshot(),
            "active_goals": len(self._goal_stack),
            "pending_subtasks": {
                k: len(v) for k, v in self._pending_subtasks.items()
            },
            "completed_subtasks": {
                k: len(v) for k, v in self._completed_subtasks.items()
            },
        }
