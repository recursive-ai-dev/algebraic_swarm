"""
Forward-chaining rule engine with algebraic pattern matching.
Completely deterministic — same input always produces same output.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
from core.algebra import Expression, AlgebraLaws, C
from core.types import Operator, ConceptCategory, AgentRole
from core.registry import RuleSpec, Registry


@dataclass
class RuleMatch:
    """Result of matching a rule against an expression."""
    rule: RuleSpec
    bindings: Dict[str, Any]
    matched_expression: Expression


class RuleEngine:
    """
    Deterministic forward-chaining rule engine.
    Applies rules in priority order until no more rules fire (fixed point).
    """

    def __init__(self, max_iterations: int = 100):
        self.max_iterations = max_iterations
        self._custom_rules: List[RuleSpec] = []

    def add_rule(self, rule: RuleSpec):
        self._custom_rules.append(rule)
        self._custom_rules.sort(key=lambda r: r.priority)

    def get_applicable_rules(
        self, expr: Expression, role: Optional[AgentRole] = None
    ) -> List[RuleSpec]:
        """Get all rules that match the expression, in priority order."""
        registry = Registry.get()
        all_rules = registry.get_rules(role) + self._custom_rules
        all_rules.sort(key=lambda r: r.priority)

        matches = []
        for rule in all_rules:
            try:
                if rule.pattern(expr):
                    matches.append(rule)
            except Exception:
                continue
        return matches

    def apply_once(
        self, expr: Expression, context: Dict[str, Any],
        role: Optional[AgentRole] = None
    ) -> Tuple[Expression, Optional[RuleSpec]]:
        """Apply the highest-priority matching rule once."""
        rules = self.get_applicable_rules(expr, role)
        for rule in rules:
            try:
                result = rule.transform(expr, context)
                if result != expr:  # Rule actually changed something
                    return result, rule
            except Exception:
                continue
        return expr, None

    def evaluate(
        self, expr: Expression, context: Dict[str, Any],
        role: Optional[AgentRole] = None
    ) -> Tuple[Expression, List[RuleSpec]]:
        """
        Apply rules until fixed point (no rule fires) or max iterations.
        Returns the final expression and the trace of applied rules.
        """
        current = AlgebraLaws.normalize(expr)
        applied: List[RuleSpec] = []

        for _ in range(self.max_iterations):
            next_expr, rule = self.apply_once(current, context, role)
            if rule is None:
                break
            current = AlgebraLaws.normalize(next_expr)
            applied.append(rule)

        return current, applied

    def evaluate_recursive(
        self, expr: Expression, context: Dict[str, Any],
        role: Optional[AgentRole] = None
    ) -> Expression:
        """Recursively evaluate sub-expressions bottom-up, then top-level."""
        if expr.is_atomic:
            result, _ = self.evaluate(expr, context, role)
            return result

        # Evaluate children first
        new_operands = []
        for op in expr.operands:
            if isinstance(op, Expression):
                new_operands.append(
                    self.evaluate_recursive(op, context, role)
                )
            else:
                new_operands.append(op)

        rebuilt = Expression(
            operator=expr.operator,
            operands=tuple(new_operands),
            bindings=expr.bindings,
            annotation=expr.annotation,
        )

        result, _ = self.evaluate(rebuilt, context, role)
        return result
