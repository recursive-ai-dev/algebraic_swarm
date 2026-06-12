"""
Symbolic Algebra of Concepts (SAC).

This defines a formal algebraic structure where:
- Elements are ConceptAtoms
- Operations are algebraic operators (compose, union, negate, etc.)
- Expressions form trees that can be evaluated deterministically
- Rules define rewriting / simplification

This is the LANGUAGE agents use to communicate.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple, Union
from core.types import ConceptAtom, ConceptCategory, Operator
import copy


@dataclass(frozen=True)
class Expression:
    """
    An algebraic expression over concepts.
    This is the fundamental communication and reasoning unit.

    Examples:
        Atom("analyze") ⊗ Atom("data") → analyze then use data
        Atom("valid") ⊕ Atom("secure") → valid AND secure
        ¬Atom("error")                 → absence of error
        π("metrics", Atom("report"))   → extract metrics from report
    """
    operator: Optional[Operator]  # None for atomic expressions
    operands: Tuple[Union[Expression, ConceptAtom], ...]
    bindings: Tuple[Tuple[str, Any], ...] = ()
    annotation: Optional[str] = None

    @staticmethod
    def atom(name: str, category: ConceptCategory,
             domain: Optional[str] = None) -> Expression:
        """Create an atomic expression."""
        concept = ConceptAtom(name=name, category=category, domain=domain)
        return Expression(operator=None, operands=(concept,))

    @staticmethod
    def wrap(concept: ConceptAtom) -> Expression:
        """Wrap an existing ConceptAtom."""
        return Expression(operator=None, operands=(concept,))

    def compose(self, other: Expression) -> Expression:
        """Sequential composition: self ⊗ other"""
        return Expression(operator=Operator.COMPOSE, operands=(self, other))

    def union(self, other: Expression) -> Expression:
        """Parallel union: self ⊕ other"""
        return Expression(operator=Operator.UNION, operands=(self, other))

    def negate(self) -> Expression:
        """Negation: ¬self"""
        return Expression(operator=Operator.NEGATE, operands=(self,))

    def project(self, field_name: str) -> Expression:
        """Projection: π(field, self)"""
        field_atom = ConceptAtom(name=field_name, category=ConceptCategory.PROPERTY)
        return Expression(
            operator=Operator.PROJECT,
            operands=(Expression.wrap(field_atom), self)
        )

    def inject(self, context: Expression) -> Expression:
        """Injection: ι(self, context)"""
        return Expression(operator=Operator.INJECT, operands=(self, context))

    def bind(self, **kwargs) -> Expression:
        """Variable binding: β(self, bindings)"""
        new_bindings = tuple(sorted(kwargs.items()))
        return Expression(
            operator=Operator.BIND,
            operands=(self,),
            bindings=self.bindings + new_bindings
        )

    def reduce(self) -> Expression:
        """Reduction marker: ρ(self)"""
        return Expression(operator=Operator.REDUCE, operands=(self,))

    def transform(self, target: Expression) -> Expression:
        """Transform: τ(self → target)"""
        return Expression(operator=Operator.TRANSFORM, operands=(self, target))

    def guard(self, condition: Expression) -> Expression:
        """Conditional guard: γ(condition, self)"""
        return Expression(operator=Operator.GUARD, operands=(condition, self))

    def fixpoint(self) -> Expression:
        """Fixed point iteration: μ(self)"""
        return Expression(operator=Operator.FIXPOINT, operands=(self,))

    @property
    def is_atomic(self) -> bool:
        return self.operator is None

    @property
    def atom_value(self) -> Optional[ConceptAtom]:
        if self.is_atomic and len(self.operands) == 1:
            v = self.operands[0]
            return v if isinstance(v, ConceptAtom) else None
        return None

    def atoms(self) -> Set[ConceptAtom]:
        """Extract all atomic concepts from this expression."""
        result = set()
        for op in self.operands:
            if isinstance(op, ConceptAtom):
                result.add(op)
            elif isinstance(op, Expression):
                result.update(op.atoms())
        return result

    def categories(self) -> Set[ConceptCategory]:
        """Extract all categories present."""
        return {a.category for a in self.atoms()}

    def domains(self) -> Set[Optional[str]]:
        """Extract all domains referenced."""
        return {a.domain for a in self.atoms()}

    def depth(self) -> int:
        """Expression tree depth."""
        if self.is_atomic:
            return 0
        return 1 + max(
            (op.depth() if isinstance(op, Expression) else 0)
            for op in self.operands
        )

    def serialize(self) -> str:
        """Deterministic serialization to string form."""
        if self.is_atomic:
            atom = self.operands[0]
            if isinstance(atom, ConceptAtom):
                return repr(atom)
            return str(atom)

        op_symbol = self.operator.value
        parts = []
        for operand in self.operands:
            if isinstance(operand, Expression):
                parts.append(operand.serialize())
            elif isinstance(operand, ConceptAtom):
                parts.append(repr(operand))
            else:
                parts.append(str(operand))

        if self.operator == Operator.NEGATE:
            return f"{op_symbol}({parts[0]})"
        elif self.operator in (Operator.REDUCE, Operator.FIXPOINT):
            return f"{op_symbol}({parts[0]})"
        elif self.operator == Operator.BIND:
            bindings_str = ",".join(f"{k}={v}" for k, v in self.bindings)
            return f"{op_symbol}({parts[0]})[{bindings_str}]"
        else:
            return f"({' '.join([parts[0], op_symbol] + parts[1:])})"

    def __repr__(self) -> str:
        return self.serialize()

    def __hash__(self) -> int:
        return hash(self.serialize())

    def __eq__(self, other) -> bool:
        if not isinstance(other, Expression):
            return False
        return self.serialize() == other.serialize()

    # Operator overloads for fluent API
    def __matmul__(self, other: Expression) -> Expression:
        """@ operator for composition: a @ b = a ⊗ b"""
        return self.compose(other)

    def __or__(self, other: Expression) -> Expression:
        """| operator for union: a | b = a ⊕ b"""
        return self.union(other)

    def __invert__(self) -> Expression:
        """~ operator for negation: ~a = ¬a"""
        return self.negate()


# ─── Convenience Builders ────────────────────────────────────────

class C:
    """Concept builder namespace for fluent expression construction."""

    @staticmethod
    def entity(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.ENTITY, domain)

    @staticmethod
    def action(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.ACTION, domain)

    @staticmethod
    def prop(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.PROPERTY, domain)

    @staticmethod
    def relation(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.RELATION, domain)

    @staticmethod
    def constraint(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.CONSTRAINT, domain)

    @staticmethod
    def goal(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.GOAL, domain)

    @staticmethod
    def state(name: str, domain: str = None) -> Expression:
        return Expression.atom(name, ConceptCategory.STATE, domain)

    @staticmethod
    def domain(name: str) -> Expression:
        return Expression.atom(name, ConceptCategory.DOMAIN, name)


# ─── Algebra Properties / Laws ──────────────────────────────────

class AlgebraLaws:
    """
    Defines and checks algebraic laws for the concept algebra.
    Used for expression normalization and equivalence checking.
    """

    @staticmethod
    def is_idempotent_union(expr: Expression) -> bool:
        """A ⊕ A = A"""
        if expr.operator == Operator.UNION and len(expr.operands) == 2:
            return expr.operands[0] == expr.operands[1]
        return False

    @staticmethod
    def is_double_negation(expr: Expression) -> bool:
        """¬(¬A) = A"""
        if expr.operator == Operator.NEGATE:
            inner = expr.operands[0]
            return isinstance(inner, Expression) and inner.operator == Operator.NEGATE
        return False

    @staticmethod
    def normalize(expr: Expression) -> Expression:
        """Apply algebraic laws to normalize an expression."""
        if expr.is_atomic:
            return expr

        # Recursively normalize operands
        normed_ops = []
        for op in expr.operands:
            if isinstance(op, Expression):
                normed_ops.append(AlgebraLaws.normalize(op))
            else:
                normed_ops.append(op)

        normed = Expression(
            operator=expr.operator,
            operands=tuple(normed_ops),
            bindings=expr.bindings,
            annotation=expr.annotation
        )

        # Apply laws
        if AlgebraLaws.is_idempotent_union(normed):
            return normed.operands[0]

        if AlgebraLaws.is_double_negation(normed):
            inner = normed.operands[0]
            return inner.operands[0] if isinstance(inner, Expression) else inner

        # Identity: A ⊗ identity = A
        # Absorbing: A ⊗ zero = zero
        # These would be checked against known identity/zero elements

        return normed
