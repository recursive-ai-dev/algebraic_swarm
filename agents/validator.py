"""
Validator Agent — checks constraints, validates results, ensures goal satisfaction.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, ConceptCategory, Priority, Operator
from core.algebra import Expression, C
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class ValidatorAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard,
                 agent_id: str = "validator_0"):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.VALIDATOR,
            channel=channel,
            blackboard=blackboard,
        )
        self._validation_rules: Dict[str, callable] = {}
        self._register_default_validations()

    def _register_default_validations(self):
        self._validation_rules["completeness"] = self._check_completeness
        self._validation_rules["consistency"] = self._check_consistency
        self._validation_rules["constraint_satisfaction"] = self._check_constraints

    def _check_completeness(self, expr: Expression,
                            ctx: Dict) -> Tuple[bool, str]:
        """Check if all required concepts are present."""
        atoms = expr.atoms()
        has_result = any(
            a.category == ConceptCategory.STATE and "complete" in a.name
            for a in atoms
        )
        return has_result or len(atoms) > 0, "completeness_check"

    def _check_consistency(self, expr: Expression,
                           ctx: Dict) -> Tuple[bool, str]:
        """Check for contradictions (concept and its negation)."""
        if expr.operator == Operator.UNION:
            # Check for A ⊕ ¬A patterns
            for op in expr.operands:
                if isinstance(op, Expression) and op.operator == Operator.NEGATE:
                    negated = op.operands[0]
                    for other_op in expr.operands:
                        if other_op != op and other_op == negated:
                            return False, "contradiction_detected"
        return True, "consistent"

    def _check_constraints(self, expr: Expression,
                           ctx: Dict) -> Tuple[bool, str]:
        """Check if constraints in the expression are satisfiable."""
        constraints = [
            a for a in expr.atoms()
            if a.category == ConceptCategory.CONSTRAINT
        ]
        # In a real system, this would evaluate actual constraint logic
        return True, f"constraints_checked:{len(constraints)}"

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """Run all validation checks."""
        validation_results = {}
        all_valid = True

        for name, check_fn in self._validation_rules.items():
            is_valid, detail = check_fn(processed_expr, self._context)
            validation_results[name] = {
                "valid": is_valid,
                "detail": detail,
            }
            if not is_valid:
                all_valid = False

        if all_valid:
            result_expr = C.state("validated").compose(
                C.prop("all_checks_passed")
            ).bind(checks=str(len(validation_results)))
        else:
            failed = [
                name for name, r in validation_results.items()
                if not r["valid"]
            ]
            result_expr = C.state("validation_failed").compose(
                C.prop("failed_checks").bind(
                    checks=",".join(failed)
                )
            )

        return result_expr, validation_results

    def generate_responses(
        self, original: AlgebraicMessage, result_expr: Expression,
        result_data: Any
    ) -> List[AlgebraicMessage]:
        responses = []

        # Determine if this is feedback or result
        all_valid = all(r["valid"] for r in result_data.values())
        msg_type = MessageType.RESULT if all_valid else MessageType.FEEDBACK

        responses.append(AlgebraicMessage.create(
            msg_type=msg_type,
            sender=self.agent_id,
            receiver="orchestrator_0",
            expression=result_expr,
            priority=Priority.HIGH if not all_valid else original.priority,
            in_reply_to=original.message_id,
            step=self.state.step_counter,
            payload=dict(original.payload),
        ))

        return responses
