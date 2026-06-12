"""
Analyst Agent — processes ENTITY, RELATION, and PROPERTY concepts.
Extracts structure, identifies patterns, resolves references.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, ConceptCategory, Priority
from core.algebra import Expression, C
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class AnalystAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard,
                 agent_id: str = "analyst_0"):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.ANALYST,
            channel=channel,
            blackboard=blackboard,
        )
        self._analysis_results: Dict[str, Dict] = {}

    def _setup_subscriptions(self):
        super()._setup_subscriptions()
        self.channel.subscribe(self.agent_id, MessageType.QUERY)

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """
        Analyze the expression:
        1. Extract entities and their relationships
        2. Identify properties and constraints
        3. Build a structured analysis
        """
        atoms = processed_expr.atoms()

        # Categorize atoms
        entities = [a for a in atoms if a.category == ConceptCategory.ENTITY]
        relations = [a for a in atoms if a.category == ConceptCategory.RELATION]
        properties = [a for a in atoms if a.category == ConceptCategory.PROPERTY]
        actions = [a for a in atoms if a.category == ConceptCategory.ACTION]

        # Build analysis result
        analysis = {
            "entities": [a.name for a in entities],
            "relations": [a.name for a in relations],
            "properties": [a.name for a in properties],
            "actions": [a.name for a in actions],
            "complexity": processed_expr.depth(),
            "atom_count": len(atoms),
            "domains": [d for d in processed_expr.domains() if d],
        }

        # Construct result expression
        # Entity map: entities connected by discovered relations
        result_parts = []

        if entities:
            entity_expr = Expression.wrap(entities[0])
            for e in entities[1:]:
                entity_expr = entity_expr.union(Expression.wrap(e))
            result_parts.append(
                C.prop("entity_map").compose(entity_expr)
            )

        if relations:
            rel_expr = Expression.wrap(relations[0])
            for r in relations[1:]:
                rel_expr = rel_expr.union(Expression.wrap(r))
            result_parts.append(
                C.prop("relation_map").compose(rel_expr)
            )

        # Build analysis expression
        if result_parts:
            result_expr = result_parts[0]
            for p in result_parts[1:]:
                result_expr = result_expr.union(p)
        else:
            result_expr = C.state("analyzed").bind(
                atom_count=str(len(atoms))
            )

        result_expr = C.state("analysis_complete").compose(result_expr)

        self._analysis_results[message.message_id] = analysis
        return result_expr, analysis

    def generate_responses(
        self, original: AlgebraicMessage, result_expr: Expression,
        result_data: Any
    ) -> List[AlgebraicMessage]:
        responses = []

        # Always report back to orchestrator
        responses.append(AlgebraicMessage.create(
            msg_type=MessageType.RESULT,
            sender=self.agent_id,
            receiver="orchestrator_0",
            expression=result_expr,
            priority=original.priority,
            in_reply_to=original.message_id,
            step=self.state.step_counter,
            payload=dict(original.payload),
        ))

        return responses
