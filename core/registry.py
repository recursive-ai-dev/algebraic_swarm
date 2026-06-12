"""
Centralized registry for agents, rules, and concept mappings.
All lookups are deterministic — no randomness, no external calls.
"""

from __future__ import annotations
from typing import Callable, Dict, List, Optional, Set, Tuple, Type
from core.types import AgentRole, ConceptCategory, ConceptAtom
from core.algebra import Expression
from dataclasses import dataclass, field
import re


@dataclass
class RuleSpec:
    """A deterministic rewriting rule."""
    rule_id: str
    name: str
    priority: int  # Lower = higher priority
    pattern: Callable[[Expression], bool]  # Match predicate
    transform: Callable[[Expression, Dict], Expression]  # Rewrite function
    target_roles: Tuple[AgentRole, ...] = ()  # Empty = all
    description: str = ""


@dataclass
class DomainMapping:
    """Maps domain concepts to agent capabilities."""
    domain_name: str
    concept_atoms: Dict[str, ConceptAtom] = field(default_factory=dict)
    action_handlers: Dict[str, Callable] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)


class Registry:
    """
    Singleton registry for the entire swarm system.
    Thread-safe in single-threaded deterministic execution.
    """

    _instance: Optional[Registry] = None

    def __init__(self):
        self._agents: Dict[str, any] = {}
        self._roles: Dict[AgentRole, List[str]] = {r: [] for r in AgentRole}
        self._rules: Dict[str, RuleSpec] = {}
        self._rules_by_priority: List[RuleSpec] = []
        self._domains: Dict[str, DomainMapping] = {}
        self._concept_index: Dict[str, ConceptAtom] = {}
        self._routing_table: Dict[ConceptCategory, List[AgentRole]] = {
            ConceptCategory.ENTITY: [AgentRole.ANALYST, AgentRole.EXECUTOR],
            ConceptCategory.ACTION: [AgentRole.EXECUTOR, AgentRole.PLANNER],
            ConceptCategory.PROPERTY: [AgentRole.VALIDATOR, AgentRole.ANALYST],
            ConceptCategory.RELATION: [AgentRole.ANALYST, AgentRole.PLANNER],
            ConceptCategory.CONSTRAINT: [AgentRole.VALIDATOR, AgentRole.PLANNER],
            ConceptCategory.GOAL: [AgentRole.ORCHESTRATOR, AgentRole.PLANNER],
            ConceptCategory.STATE: [AgentRole.ORCHESTRATOR, AgentRole.VALIDATOR],
            ConceptCategory.DOMAIN: [AgentRole.ORCHESTRATOR],
        }

    @classmethod
    def get(cls) -> Registry:
        if cls._instance is None:
            cls._instance = Registry()
        return cls._instance

    @classmethod
    def reset(cls):
        cls._instance = None

    # ─── Agent Registration ──────────────────────────

    def register_agent(self, agent_id: str, agent: any, role: AgentRole):
        self._agents[agent_id] = agent
        self._roles[role].append(agent_id)

    def get_agent(self, agent_id: str) -> any:
        return self._agents.get(agent_id)

    def get_agents_by_role(self, role: AgentRole) -> List[any]:
        return [self._agents[aid] for aid in self._roles.get(role, [])]

    def get_all_agents(self) -> Dict[str, any]:
        return dict(self._agents)

    # ─── Rule Registration ───────────────────────────

    def register_rule(self, rule: RuleSpec):
        self._rules[rule.rule_id] = rule
        self._rules_by_priority.append(rule)
        self._rules_by_priority.sort(key=lambda r: r.priority)

    def get_rules(self, role: Optional[AgentRole] = None) -> List[RuleSpec]:
        if role is None:
            return list(self._rules_by_priority)
        return [
            r for r in self._rules_by_priority
            if not r.target_roles or role in r.target_roles
        ]

    # ─── Domain Registration ────────────────────────

    def register_domain(self, domain: DomainMapping):
        self._domains[domain.domain_name] = domain
        for name, atom in domain.concept_atoms.items():
            self._concept_index[atom.signature] = atom

    def get_domain(self, name: str) -> Optional[DomainMapping]:
        return self._domains.get(name)

    # ─── Routing ────────────────────────────────────

    def resolve_roles(self, expr: Expression) -> List[AgentRole]:
        """Determine which agent roles should handle an expression."""
        categories = expr.categories()
        roles: Set[AgentRole] = set()
        for cat in categories:
            roles.update(self._routing_table.get(cat, []))
        # Sort for determinism
        return sorted(roles, key=lambda r: r.value)

    def route_to_agents(self, expr: Expression) -> List[str]:
        """Get specific agent IDs that should process an expression."""
        roles = self.resolve_roles(expr)
        agents = []
        for role in roles:
            agents.extend(self._roles.get(role, []))
        return agents
