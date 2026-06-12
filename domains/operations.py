"""
Operations and logistics domain concepts.
Inferred from architectural patterns in software and research domains.
"""

from core.types import ConceptCategory, ConceptAtom, AgentRole
from core.algebra import Expression, C
from core.registry import RuleSpec, DomainMapping, Registry


def register_operations_domain():
    """Register operations/logistics domain with the global registry."""
    concepts = {
        # Entities
        "resource": ConceptAtom("resource", ConceptCategory.ENTITY, "operations"),
        "task": ConceptAtom("task", ConceptCategory.ENTITY, "operations"),
        "schedule": ConceptAtom("schedule", ConceptCategory.ENTITY, "operations"),
        "capacity": ConceptAtom("capacity", ConceptCategory.ENTITY, "operations"),
        "workflow": ConceptAtom("workflow", ConceptCategory.ENTITY, "operations"),
        "milestone": ConceptAtom("milestone", ConceptCategory.ENTITY, "operations"),

        # Actions
        "allocate": ConceptAtom("allocate", ConceptCategory.ACTION, "operations"),
        "schedule_task": ConceptAtom("schedule_task", ConceptCategory.ACTION, "operations"),
        "monitor": ConceptAtom("monitor", ConceptCategory.ACTION, "operations"),
        "report": ConceptAtom("report", ConceptCategory.ACTION, "operations"),
        "optimize_resources": ConceptAtom("optimize_resources", ConceptCategory.ACTION, "operations"),
        "escalate": ConceptAtom("escalate", ConceptCategory.ACTION, "operations"),

        # Properties
        "available": ConceptAtom("available", ConceptCategory.PROPERTY, "operations"),
        "efficient": ConceptAtom("efficient", ConceptCategory.PROPERTY, "operations"),
        "reliable": ConceptAtom("reliable", ConceptCategory.PROPERTY, "operations"),
        "scalable": ConceptAtom("scalable", ConceptCategory.PROPERTY, "operations"),

        # Constraints
        "deadline": ConceptAtom("deadline", ConceptCategory.CONSTRAINT, "operations"),
        "budget": ConceptAtom("budget", ConceptCategory.CONSTRAINT, "operations"),
        "capacity_limit": ConceptAtom("capacity_limit", ConceptCategory.CONSTRAINT, "operations"),
        "resource_availability": ConceptAtom("resource_availability", ConceptCategory.CONSTRAINT, "operations"),

        # Goals
        "complete_workflow": ConceptAtom("complete_workflow", ConceptCategory.GOAL, "operations"),
        "optimize_efficiency": ConceptAtom("optimize_efficiency", ConceptCategory.GOAL, "operations"),
        "maintain_sla": ConceptAtom("maintain_sla", ConceptCategory.GOAL, "operations"),

        # Relations
        "depends_on": ConceptAtom("depends_on", ConceptCategory.RELATION, "operations"),
        "allocated_to": ConceptAtom("allocated_to", ConceptCategory.RELATION, "operations"),
        "blocks": ConceptAtom("blocks", ConceptCategory.RELATION, "operations"),
    }

    def _workflow_scheduling_pattern(expr: Expression) -> bool:
        atoms = expr.atoms()
        names = {a.name for a in atoms}
        return "complete_workflow" in names or "schedule_task" in names

    def _workflow_scheduling_transform(expr: Expression, ctx: dict) -> Expression:
        """Rule: complete_workflow → allocate ⊗ schedule ⊗ monitor ⊗ report"""
        return (
            C.action("allocate", "operations")
            .compose(C.action("schedule_task", "operations"))
            .compose(C.action("monitor", "operations"))
            .compose(C.action("report", "operations"))
        )

    def _capacity_check_pattern(expr: Expression) -> bool:
        atoms = expr.atoms()
        names = {a.name for a in atoms}
        return "capacity" in names or "allocate" in names

    def _capacity_check_transform(expr: Expression, ctx: dict) -> Expression:
        """Rule: allocate ⊗ X → check_capacity ⊗ allocate ⊗ X"""
        check_expr = C.action("check_capacity", "operations")
        return check_expr.compose(expr)

    rules = [
        RuleSpec(
            rule_id="OPS001",
            name="workflow_scheduling_pipeline",
            priority=9,
            pattern=_workflow_scheduling_pattern,
            transform=_workflow_scheduling_transform,
            target_roles=(AgentRole.PLANNER,),
            description="Workflow completion decomposes into allocate→schedule→monitor→report",
        ),
        RuleSpec(
            rule_id="OPS002",
            name="capacity_check_before_allocation",
            priority=7,
            pattern=_capacity_check_pattern,
            transform=_capacity_check_transform,
            target_roles=(AgentRole.VALIDATOR, AgentRole.PLANNER),
            description="Resource allocation must be preceded by capacity check",
        ),
    ]

    domain = DomainMapping(
        domain_name="operations",
        concept_atoms=concepts,
        constraints=["deadline", "budget", "capacity_limit", "resource_availability"],
    )

    registry = Registry.get()
    registry.register_domain(domain)
    for rule in rules:
        registry.register_rule(rule)
