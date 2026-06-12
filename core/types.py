"""
Core type definitions for the Algebraic Swarm Intelligence System.
All types are deterministic, serializable, and offline-ready.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import (
    Any, Dict, FrozenSet, List, Optional, Set, Tuple, Union, Callable
)
from uuid import uuid4
import hashlib
import json
from datetime import datetime


class ConceptCategory(Enum):
    """Fundamental categories in the concept algebra."""
    ENTITY = auto()      # Nouns: data, model, user, system
    ACTION = auto()      # Verbs: analyze, transform, validate
    PROPERTY = auto()    # Adjectives: valid, optimal, secure
    RELATION = auto()    # Connectives: depends_on, produces, requires
    CONSTRAINT = auto()  # Boundaries: max, min, within, before
    GOAL = auto()        # Objectives: optimize, satisfy, complete
    STATE = auto()       # Conditions: ready, processing, done, failed
    DOMAIN = auto()      # Context: software, research, operations


class Operator(Enum):
    """Algebraic operators for concept composition."""
    COMPOSE = "⊗"       # Sequential composition: A then B
    UNION = "⊕"          # Parallel union: A and B together
    NEGATE = "¬"         # Negation / absence: not A
    PROJECT = "π"        # Projection: extract sub-concept
    INJECT = "ι"         # Injection: embed into larger context
    BIND = "β"           # Variable binding: parameterize
    REDUCE = "ρ"         # Reduction: simplify / aggregate
    TRANSFORM = "τ"      # Transform: map between domains
    GUARD = "γ"          # Conditional guard: if-then
    FIXPOINT = "μ"       # Fixed point: iterate until stable


class Priority(Enum):
    CRITICAL = 0
    HIGH = 1
    MEDIUM = 2
    LOW = 3
    BACKGROUND = 4


class AgentRole(Enum):
    ORCHESTRATOR = "orchestrator"
    ANALYST = "analyst"
    PLANNER = "planner"
    EXECUTOR = "executor"
    VALIDATOR = "validator"
    SYNTHESIZER = "synthesizer"


@dataclass(frozen=True)
class ConceptAtom:
    """
    An atomic concept — the smallest unit in the algebra.
    Immutable and hashable for use as algebra elements.
    """
    name: str
    category: ConceptCategory
    domain: Optional[str] = None
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __repr__(self) -> str:
        domain_str = f"{self.domain}::" if self.domain else ""
        return f"{domain_str}{self.name}:{self.category.name[0]}"

    @property
    def signature(self) -> str:
        return f"{self.domain or '*'}.{self.category.name}.{self.name}"

    def __hash__(self) -> int:
        return hash(self.signature)

    def __eq__(self, other) -> bool:
        if not isinstance(other, ConceptAtom):
            return False
        return self.signature == other.signature


@dataclass(frozen=True)
class TaskSpec:
    """Deterministic task specification."""
    task_id: str
    goal_expression: str  # Serialized algebraic expression
    input_bindings: Tuple[Tuple[str, str], ...] = ()
    constraints: Tuple[str, ...] = ()
    priority: Priority = Priority.MEDIUM
    parent_task_id: Optional[str] = None
    deadline_step: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "goal_expression": self.goal_expression,
            "input_bindings": dict(self.input_bindings),
            "constraints": list(self.constraints),
            "priority": self.priority.name,
            "parent_task_id": self.parent_task_id,
        }


@dataclass
class AgentState:
    """Mutable agent state, tracked deterministically."""
    agent_id: str
    role: AgentRole
    status: str = "idle"
    current_task: Optional[str] = None
    completed_tasks: List[str] = field(default_factory=list)
    knowledge_base: Dict[str, Any] = field(default_factory=dict)
    step_counter: int = 0
    error_log: List[str] = field(default_factory=list)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "role": self.role.value,
            "status": self.status,
            "current_task": self.current_task,
            "step": self.step_counter,
            "tasks_done": len(self.completed_tasks),
        }


def deterministic_id(prefix: str, *parts: str) -> str:
    """Generate a deterministic ID from parts."""
    content = "|".join(parts)
    h = hashlib.sha256(content.encode()).hexdigest()[:12]
    return f"{prefix}_{h}"
