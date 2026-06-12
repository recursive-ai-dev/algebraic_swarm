"""
Research and analysis domain concepts.
"""

from core.types import ConceptCategory, ConceptAtom, AgentRole
from core.algebra import Expression, C
from core.registry import RuleSpec, DomainMapping, Registry


def register_research_domain():
    concepts = {
        "dataset": ConceptAtom("dataset", ConceptCategory.ENTITY, "research"),
        "hypothesis": ConceptAtom("hypothesis", ConceptCategory.ENTITY, "research"),
        "experiment": ConceptAtom("experiment", ConceptCategory.ENTITY, "research"),
        "model": ConceptAtom("model", ConceptCategory.ENTITY, "research"),
        "paper": ConceptAtom("paper", ConceptCategory.ENTITY, "research"),
        "collect_data": ConceptAtom("collect_data", ConceptCategory.ACTION, "research"),
        "analyze_data": ConceptAtom("analyze_data", ConceptCategory.ACTION, "research"),
        "train_model": ConceptAtom("train_model", ConceptCategory.ACTION, "research"),
        "evaluate": ConceptAtom("evaluate", ConceptCategory.ACTION, "research"),
        "publish": ConceptAtom("publish", ConceptCategory.ACTION, "research"),
        "statistically_significant": ConceptAtom("statistically_significant", ConceptCategory.CONSTRAINT, "research"),
        "reproducible": ConceptAtom("reproducible", ConceptCategory.CONSTRAINT, "research"),
        "discover": ConceptAtom("discover", ConceptCategory.GOAL, "research"),
        "prove_hypothesis": ConceptAtom("prove_hypothesis", ConceptCategory.GOAL, "research"),
    }

    def _research_pipeline_pattern(expr):
        return any(a.name == "discover" or a.name == "prove_hypothesis"
                   for a in expr.atoms())

    def _research_pipeline_transform(expr, ctx):
        return (
            C.action("collect_data", "research")
            .compose(C.action("analyze_data", "research"))
            .compose(C.action("train_model", "research"))
            .compose(C.action("evaluate", "research"))
            .compose(C.action("publish", "research"))
        )

    rules = [
        RuleSpec(
            rule_id="RES001",
            name="research_pipeline",
            priority=10,
            pattern=_research_pipeline_pattern,
            transform=_research_pipeline_transform,
            target_roles=(AgentRole.PLANNER,),
            description="Research goals decompose into data→analyze→model→evaluate→publish",
        ),
    ]

    domain = DomainMapping(
        domain_name="research",
        concept_atoms=concepts,
        constraints=["statistically_significant", "reproducible"],
    )

    registry = Registry.get()
    registry.register_domain(domain)
    for rule in rules:
        registry.register_rule(rule)
