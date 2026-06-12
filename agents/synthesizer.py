"""
Synthesizer Agent — combines results from all agents into final output.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from agents.base import BaseAgent
from core.types import AgentRole, Priority
from core.algebra import Expression, C
from communication.message import AlgebraicMessage, MessageType
from communication.channel import Channel
from communication.blackboard import Blackboard


class SynthesizerAgent(BaseAgent):

    def __init__(self, channel: Channel, blackboard: Blackboard,
                 agent_id: str = "synthesizer_0"):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.SYNTHESIZER,
            channel=channel,
            blackboard=blackboard,
        )
        self._collected_results: List[Tuple[str, Expression, Any]] = []

    def _setup_subscriptions(self):
        super()._setup_subscriptions()

    def process(
        self, message: AlgebraicMessage, processed_expr: Expression,
        applied_rules: list
    ) -> Tuple[Expression, Optional[Any]]:
        """Synthesize all available results into a final expression."""

        # Gather everything from the blackboard
        bb_snapshot = self.blackboard.snapshot()
        bb_keys = self.blackboard.keys()

        # Collect all results
        all_results = {}
        for key in bb_keys:
            entry = self.blackboard.read(key)
            if entry:
                all_results[key] = {
                    "value": entry.value,
                    "author": entry.author,
                    "step": entry.step,
                    "expression": entry.expression.serialize(),
                }

        # Group by author (agent)
        by_agent: Dict[str, List] = {}
        for key, data in all_results.items():
            author = data["author"]
            if author not in by_agent:
                by_agent[author] = []
            by_agent[author].append(data)

        # Build synthesis expression
        synthesis_parts = []
        summary = {}

        for agent_id, results in sorted(by_agent.items()):
            agent_summary = C.entity(agent_id).bind(
                contributions=str(len(results)),
                last_step=str(max(r["step"] for r in results)),
            )
            synthesis_parts.append(agent_summary)
            summary[agent_id] = {
                "contributions": len(results),
                "steps": [r["step"] for r in results],
            }

        if synthesis_parts:
            synth_expr = synthesis_parts[0]
            for p in synthesis_parts[1:]:
                synth_expr = synth_expr.union(p)
            synth_expr = C.state("synthesis_complete").compose(synth_expr)
        else:
            synth_expr = C.state("synthesis_complete").compose(
                C.state("no_results")
            )

        final_data = {
            "summary": summary,
            "total_contributions": sum(
                len(r) for r in by_agent.values()
            ),
            "agents_involved": list(by_agent.keys()),
            "blackboard_keys": bb_keys,
            "goal_expression": processed_expr.serialize(),
        }

        return synth_expr, final_data

    def generate_responses(
        self, original: AlgebraicMessage, result_expr: Expression,
        result_data: Any
    ) -> List[AlgebraicMessage]:
        responses = []

        responses.append(AlgebraicMessage.create(
            msg_type=MessageType.RESULT,
            sender=self.agent_id,
            receiver="orchestrator_0",
            expression=result_expr,
            priority=Priority.HIGH,
            in_reply_to=original.message_id,
            step=self.state.step_counter,
            payload={"final": "true"},
        ))

        return responses
