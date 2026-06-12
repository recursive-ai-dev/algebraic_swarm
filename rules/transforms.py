"""
Built-in algebraic transformation rules.
These form the 'instruction set' of the swarm's reasoning.
"""

from core.algebra import Expression, C
from core.types import Operator, ConceptCategory, AgentRole
from core.registry import RuleSpec
from typing import Dict, Any, Optional


# ─── Pattern Helpers ─────────────────────────────────────────────

def has_operator(op: Operator):
    """Create a pattern that matches expressions with a given operator."""
    def pattern(expr: Expression) -> bool:
        return expr.operator == op
    return pattern


def has_category(cat: ConceptCategory):
    """Match expressions containing atoms of a given category."""
    def pattern(expr: Expression) -> bool:
        return cat in expr.categories()
    return pattern


def has_atom_named(name: str):
    """Match expressions containing an atom with the given name."""
    def pattern(expr: Expression) -> bool:
        return any(a.name == name for a in expr.atoms())
    return pattern


def has_domain(domain: str):
    def pattern(expr: Expression) -> bool:
        return domain in expr.domains()
    return pattern


def is_goal_action_composition():
    """Match GOAL ⊗ <other> patterns that need decomposition into plan→execute→validate."""
    def pattern(expr: Expression) -> bool:
        if expr.operator != Operator.COMPOSE:
            return False
        if len(expr.operands) < 2:
            return False
        
        left_cats = expr.operands[0].categories() if isinstance(expr.operands[0], Expression) else set()
        right_cats = expr.operands[1].categories() if isinstance(expr.operands[1], Expression) else set()
        
        # Only match GOAL on the left side (not already decomposed)
        left_is_goal = ConceptCategory.GOAL in left_cats
        
        return left_is_goal
    return pattern

def decompose_goal_action(expr: Expression, ctx: Dict[str, Any]) -> Expression:
    """
    Decompose GOAL ⊗ other into planning expression for orchestrator use.
    """
    left_is_goal = isinstance(expr.operands[0], Expression) and \
                   ConceptCategory.GOAL in expr.operands[0].categories()
    
    if not left_is_goal:
        return expr

    goal_part = expr.operands[0]
    other_part = expr.operands[1]

    plan = C.action("plan").compose(goal_part)
    execute = C.action("execute").compose(other_part)
    validate = C.action("validate").compose(
        C.entity("result").union(goal_part)
    )

    return plan.compose(execute).compose(validate)


def resolve_projection(expr: Expression, ctx: Dict[str, Any]) -> Expression:
    """
    Resolve π(field, entity) by looking up field in context.
    """
    if expr.operator != Operator.PROJECT or len(expr.operands) != 2:
        return expr

    field_expr = expr.operands[0]
    source_expr = expr.operands[1]

    if isinstance(field_expr, Expression) and field_expr.atom_value:
        field_name = field_expr.atom_value.name
        # Check if context has this projection
        if field_name in ctx:
            return C.entity(f"resolved_{field_name}").bind(
                value=str(ctx[field_name]),
                source=source_expr.serialize()
            )

    return expr


def propagate_constraint(expr: Expression, ctx: Dict[str, Any]) -> Expression:
    """
    When a CONSTRAINT is composed with an ACTION, wrap the action
    in a guard: γ(constraint, action)
    """
    if expr.operator != Operator.COMPOSE:
        return expr
    if len(expr.operands) != 2:
        return expr

    left, right = expr.operands
    if not isinstance(left, Expression) or not isinstance(right, Expression):
        return expr

    left_cats = left.categories()
    right_cats = right.categories()

    if ConceptCategory.CONSTRAINT in left_cats and ConceptCategory.ACTION in right_cats:
        return right.guard(left)

    return expr


def reduce_union_duplicates(expr: Expression, ctx: Dict[str, Any]) -> Expression:
    """Flatten and deduplicate union expressions."""
    if expr.operator != Operator.UNION:
        return expr

    # Collect all union members
    members = []
    _flatten_union(expr, members)

    # Deduplicate by serialization
    seen = set()
    unique = []
    for m in members:
        key = m.serialize() if isinstance(m, Expression) else repr(m)
        if key not in seen:
            seen.add(key)
            unique.append(m)

    if len(unique) == 1:
        return unique[0] if isinstance(unique[0], Expression) else Expression.wrap(unique[0])

    # Rebuild balanced union tree
    result = unique[0] if isinstance(unique[0], Expression) else Expression.wrap(unique[0])
    for m in unique[1:]:
        other = m if isinstance(m, Expression) else Expression.wrap(m)
        result = result.union(other)
    return result


def _flatten_union(expr, members):
    if isinstance(expr, Expression) and expr.operator == Operator.UNION:
        for op in expr.operands:
            _flatten_union(op, members)
    else:
        members.append(expr)


def apply_transform_mapping(expr: Expression, ctx: Dict[str, Any]) -> Expression:
    """
    Resolve τ(source, target) by looking up domain transforms.
    """
    if expr.operator != Operator.TRANSFORM:
        return expr

    source, target = expr.operands[0], expr.operands[1]
    source_domains = source.domains() if isinstance(source, Expression) else set()
    target_domains = target.domains() if isinstance(target, Expression) else set()

    # Mark as transformed
    return C.state("transformed").bind(
        source=source.serialize() if isinstance(source, Expression) else str(source),
        target=target.serialize() if isinstance(target, Expression) else str(target),
        source_domain=str(source_domains),
        target_domain=str(target_domains),
    )


# ─── Rule Definitions ────────────────────────────────────────────

BUILTIN_RULES = [
    RuleSpec(
        rule_id="R001",
        name="decompose_goal_action",
        priority=10,
        pattern=is_goal_action_composition(),
        transform=decompose_goal_action,
        target_roles=(),  # Disabled for now - orchestrator handles decomposition directly
        description="Decompose GOAL⊗ACTION into plan→execute→validate pipeline",
    ),
    RuleSpec(
        rule_id="R002",
        name="resolve_projection",
        priority=20,
        pattern=has_operator(Operator.PROJECT),
        transform=resolve_projection,
        target_roles=(AgentRole.ANALYST,),
        description="Resolve field projections from context",
    ),
    RuleSpec(
        rule_id="R003",
        name="propagate_constraint",
        priority=15,
        pattern=lambda e: (
            e.operator == Operator.COMPOSE and
            ConceptCategory.CONSTRAINT in e.categories() and
            ConceptCategory.ACTION in e.categories()
        ),
        transform=propagate_constraint,
        target_roles=(AgentRole.VALIDATOR, AgentRole.PLANNER),
        description="Wrap constrained actions in guards",
    ),
    RuleSpec(
        rule_id="R004",
        name="reduce_union_duplicates",
        priority=5,
        pattern=has_operator(Operator.UNION),
        transform=reduce_union_duplicates,
        description="Deduplicate union members",
    ),
    RuleSpec(
        rule_id="R005",
        name="apply_transform",
        priority=25,
        pattern=has_operator(Operator.TRANSFORM),
        transform=apply_transform_mapping,
        target_roles=(AgentRole.EXECUTOR,),
        description="Resolve cross-domain transforms",
    ),
]


def register_builtin_rules():
    """Register all built-in rules with the global registry."""
    from core.registry import Registry
    reg = Registry.get()
    for rule in BUILTIN_RULES:
        reg.register_rule(rule)
