"""
Deterministic inference layer for the rule engine.
Provides utilities for deriving conclusions from algebraic expressions.
"""

from typing import Dict, List, Any, Optional, Tuple
from core.algebra import Expression, C
from core.types import ConceptCategory, ConceptAtom
from rules.engine import RuleEngine


class Inference:
    """Deterministic inference utilities."""

    @staticmethod
    def derives_goal(expr: Expression) -> bool:
        """Check if expression contains or implies a goal."""
        atoms = expr.atoms()
        return any(a.category == ConceptCategory.GOAL for a in atoms)

    @staticmethod
    def derives_action(expr: Expression) -> bool:
        """Check if expression contains or implies an action."""
        atoms = expr.atoms()
        return any(a.category == ConceptCategory.ACTION for a in atoms)

    @staticmethod
    def derives_constraint(expr: Expression) -> bool:
        """Check if expression contains or implies a constraint."""
        atoms = expr.atoms()
        return any(a.category == ConceptCategory.CONSTRAINT for a in atoms)

    @staticmethod
    def extract_goals(expr: Expression) -> List[ConceptAtom]:
        """Extract all goal atoms from an expression."""
        atoms = expr.atoms()
        return [a for a in atoms if a.category == ConceptCategory.GOAL]

    @staticmethod
    def extract_actions(expr: Expression) -> List[ConceptAtom]:
        """Extract all action atoms from an expression."""
        atoms = expr.atoms()
        return [a for a in atoms if a.category == ConceptCategory.ACTION]

    @staticmethod
    def extract_constraints(expr: Expression) -> List[ConceptAtom]:
        """Extract all constraint atoms from an expression."""
        atoms = expr.atoms()
        return [a for a in atoms if a.category == ConceptCategory.CONSTRAINT]

    @staticmethod
    def extract_entities(expr: Expression) -> List[ConceptAtom]:
        """Extract all entity atoms from an expression."""
        atoms = expr.atoms()
        return [a for a in atoms if a.category == ConceptCategory.ENTITY]

    @staticmethod
    def derive_category_sequence(expr: Expression) -> List[ConceptCategory]:
        """
        Derive a sequence of categories that should be processed in order.
        Used for determining execution pipelines.
        """
        categories = expr.categories()

        # Standard processing order
        order = [
            ConceptCategory.ENTITY,
            ConceptCategory.ACTION,
            ConceptCategory.CONSTRAINT,
            ConceptCategory.GOAL,
            ConceptCategory.STATE,
        ]

        sequence = []
        for cat in order:
            if cat in categories:
                sequence.append(cat)

        # Add remaining categories
        for cat in categories:
            if cat not in sequence:
                sequence.append(cat)

        return sequence
