"""
Software engineering domain concepts and rules.
"""

from core.types import ConceptCategory, ConceptAtom, AgentRole
from core.algebra import Expression, C
from core.registry import RuleSpec, DomainMapping, Registry


def create_software_domain() -> tuple:
    """Define the software engineering concept space."""

    concepts = {
        # Entities
        "codebase": ConceptAtom("codebase", ConceptCategory.ENTITY, "software"),
        "module": ConceptAtom("module", ConceptCategory.ENTITY, "software"),
        "api": ConceptAtom("api", ConceptCategory.ENTITY, "software"),
        "database": ConceptAtom("database", ConceptCategory.ENTITY, "software"),
        "test_suite": ConceptAtom("test_suite", ConceptCategory.ENTITY, "software"),
        "deployment": ConceptAtom("deployment", ConceptCategory.ENTITY, "software"),
        "bug": ConceptAtom("bug", ConceptCategory.ENTITY, "software"),
        "feature": ConceptAtom("feature", ConceptCategory.ENTITY, "software"),

        # Actions
        "refactor": ConceptAtom("refactor", ConceptCategory.ACTION, "software"),
        "test": ConceptAtom("test", ConceptCategory.ACTION, "software"),
        "deploy": ConceptAtom("deploy", ConceptCategory.ACTION, "software"),
        "review": ConceptAtom("review", ConceptCategory.ACTION, "software"),
        "debug": ConceptAtom("debug", ConceptCategory.ACTION, "software"),
        "optimize": ConceptAtom("optimize", ConceptCategory.ACTION, "software"),
        "integrate": ConceptAtom("integrate", ConceptCategory.ACTION, "software"),

        # Properties
        "performant": ConceptAtom("performant", ConceptCategory.PROPERTY, "software"),
        "secure": ConceptAtom("secure", ConceptCategory.PROPERTY, "software"),
        "maintainable": ConceptAtom("maintainable", ConceptCategory.PROPERTY, "software"),
        "tested": ConceptAtom("tested", ConceptCategory.PROPERTY, "software"),
        "documented": ConceptAtom("documented", ConceptCategory.PROPERTY, "software"),

        # Constraints
        "coverage_threshold": ConceptAtom("coverage_threshold", ConceptCategory.CONSTRAINT, "software"),
        "latency_budget": ConceptAtom("latency_budget", ConceptCategory.CONSTRAINT, "software"),
        "backward_compatible": ConceptAtom("backward_compatible", ConceptCategory.CONSTRAINT, "software"),

        # Goals
        "ship_feature": ConceptAtom("ship_feature", ConceptCategory.GOAL, "software"),
        "fix_bug": ConceptAtom("fix_bug", ConceptCategory.GOAL, "software"),
        "improve_performance": ConceptAtom("improve_performance", ConceptCategory.GOAL, "software"),

        # Relations
        "depends_on": ConceptAtom("depends_on", ConceptCategory.RELATION, "software"),
        "produces": ConceptAtom("produces", ConceptCategory.RELATION, "software"),
        "requires": ConceptAtom("requires", ConceptCategory.RELATION, "software"),
    }

    # Domain-specific rules
    def _deploy_requires_test_pattern(expr: Expression) -> bool:
        atoms = expr.atoms()
        names = {a.name for a in atoms}
        return "deploy" in names and "test" not in names

    def _deploy_requires_test_transform(expr: Expression,
                                        ctx: dict) -> Expression:
        """Rule: deploy ⊗ X → test ⊗ deploy ⊗ X"""
        test_step = C.action("test", "software")
        return test_step.compose(expr)

    def _bug_fix_pattern(expr: Expression) -> bool:
        atoms = expr.atoms()
        names = {a.name for a in atoms}
        return "fix_bug" in names or "debug" in names

    def _bug_fix_transform(expr: Expression, ctx: dict) -> Expression:
        """Rule: fix_bug → debug ⊗ test ⊗ review ⊗ deploy"""
        return (
            C.action("debug", "software")
            .compose(C.action("test", "software"))
            .compose(C.action("review", "software"))
            .compose(C.action("deploy", "software"))
        )

    domain_rules = [
        RuleSpec(
            rule_id="SW001",
            name="deploy_requires_testing",
            priority=8,
            pattern=_deploy_requires_test_pattern,
            transform=_deploy_requires_test_transform,
            target_roles=(AgentRole.PLANNER, AgentRole.EXECUTOR),
            description="Deployment must be preceded by testing",
        ),
        RuleSpec(
            rule_id="SW002",
            name="bug_fix_pipeline",
            priority=12,
            pattern=_bug_fix_pattern,
            transform=_bug_fix_transform,
            target_roles=(AgentRole.PLANNER,),
            description="Bug fixes follow debug→test→review→deploy pipeline",
        ),
    ]

    return DomainMapping(
        domain_name="software",
        concept_atoms=concepts,
        constraints=["coverage_threshold", "latency_budget", "backward_compatible"],
    ), domain_rules


def register_software_domain():
    """Register the software domain with the global registry."""
    registry = Registry.get()
    domain, rules = create_software_domain()
    registry.register_domain(domain)
    for rule in rules:
        registry.register_rule(rule)
