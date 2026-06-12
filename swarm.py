"""
The Swarm Controller — orchestrates the entire multi-agent system.
Runs a deterministic step-based simulation loop.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from core.algebra import Expression, C
from core.registry import Registry
from core.types import AgentRole, Priority
from communication.channel import Channel
from communication.blackboard import Blackboard
from communication.message import AlgebraicMessage, MessageType
from agents.orchestrator import OrchestratorAgent
from agents.analyst import AnalystAgent
from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.validator import ValidatorAgent
from agents.synthesizer import SynthesizerAgent
from rules.transforms import register_builtin_rules


class Swarm:
    """
    Main swarm system controller.

    Usage:
        swarm = Swarm()
        swarm.initialize()
        swarm.set_goal(my_algebraic_expression)
        result = swarm.run(max_steps=50)
    """

    def __init__(self, verbose: bool = True):
        self.channel = Channel()
        self.blackboard = Blackboard()
        self.verbose = verbose
        self._agents: Dict[str, Any] = {}
        self._orchestrator: Optional[OrchestratorAgent] = None
        self._step: int = 0
        self._max_idle_steps: int = 5  # Consecutive idle steps before stopping
        self._history: List[Dict[str, Any]] = []

    def initialize(self, domains: Optional[List[str]] = None):
        """
        Initialize the swarm with all agents and rules.
        Optionally load domain-specific concepts.
        """
        # Reset registry
        Registry.reset()

        # Register built-in rules
        register_builtin_rules()

        # Register domains
        if domains:
            for domain in domains:
                if domain == "software":
                    from domains.software import register_software_domain
                    register_software_domain()
                elif domain == "research":
                    from domains.research import register_research_domain
                    register_research_domain()
                elif domain == "operations":
                    from domains.operations import register_operations_domain
                    register_operations_domain()

        # Create agents
        self._orchestrator = OrchestratorAgent(self.channel, self.blackboard)
        self._agents["orchestrator_0"] = self._orchestrator

        analyst = AnalystAgent(self.channel, self.blackboard)
        self._agents["analyst_0"] = analyst

        planner = PlannerAgent(self.channel, self.blackboard)
        self._agents["planner_0"] = planner

        executor = ExecutorAgent(self.channel, self.blackboard)
        self._agents["executor_0"] = executor

        validator = ValidatorAgent(self.channel, self.blackboard)
        self._agents["validator_0"] = validator

        synthesizer = SynthesizerAgent(self.channel, self.blackboard)
        self._agents["synthesizer_0"] = synthesizer

        if self.verbose:
            print("=" * 60)
            print("  ALGEBRAIC SWARM INTELLIGENCE SYSTEM")
            print("  Agents initialized:", list(self._agents.keys()))
            print("=" * 60)

    def set_goal(self, goal: Expression):
        """Set the main goal for the swarm."""
        if self.verbose:
            print(f"\n[GOAL] {goal.serialize()}")
            print(f"   Atoms: {goal.atoms()}")
            print(f"   Categories: {goal.categories()}")
            print(f"   Depth: {goal.depth()}")
            print()

        self._orchestrator.set_goal(goal)

    def run(self, max_steps: int = 100) -> Dict[str, Any]:
        """
        Run the swarm until completion or max steps.
        Completely deterministic — same goal always produces same result.
        """
        idle_count = 0

        if self.verbose:
            print("-" * 60)
            print("  EXECUTION BEGINS")
            print("-" * 60)

        for step in range(max_steps):
            self._step = step
            any_activity = False

            # Process each agent in deterministic order
            for agent_id in sorted(self._agents.keys()):
                agent = self._agents[agent_id]

                if self.channel.has_messages(agent_id):
                    pending = self.channel.pending_count(agent_id)
                    outgoing = agent.step()

                    if self.verbose and outgoing:
                        print(f"  Step {step:3d} | {agent_id:20s} | "
                              f"inbox:{pending} -> sent:{len(outgoing)}")
                        for msg in outgoing:
                            expr_str = msg.expression.serialize()[:60]
                            print(f"           {'':20s} | "
                                  f"  -> {msg.receiver}: {expr_str}")

                    if outgoing:
                        any_activity = True

            # Track step
            step_record = {
                "step": step,
                "activity": any_activity,
                "agent_states": {
                    aid: a.state.snapshot()
                    for aid, a in self._agents.items()
                },
                "blackboard_size": len(self.blackboard.keys()),
                "message_log_size": len(self.channel.get_log()),
            }
            self._history.append(step_record)

            # Check termination
            if not any_activity:
                idle_count += 1
                if idle_count >= self._max_idle_steps:
                    if self.verbose:
                        print(f"\n  System idle for {idle_count} steps. "
                              f"Terminating.")
                    break
            else:
                idle_count = 0

        # Collect final results
        result = self._collect_results()

        if self.verbose:
            print()
            print("=" * 60)
            print("  EXECUTION COMPLETE")
            print("=" * 60)
            self._print_results(result)

        return result

    def _collect_results(self) -> Dict[str, Any]:
        """Collect all results from the system."""
        return {
            "total_steps": self._step + 1,
            "blackboard": self.blackboard.snapshot(),
            "blackboard_history": {
                key: [
                    {
                        "value": e.value,
                        "author": e.author,
                        "step": e.step,
                        "expr": e.expression.serialize(),
                    }
                    for e in self.blackboard.history(key)
                ]
                for key in self.blackboard.keys()
            },
            "message_log": [m.to_dict() for m in self.channel.get_log()],
            "agent_states": {
                aid: agent.state.snapshot()
                for aid, agent in self._agents.items()
            },
            "orchestrator_status": self._orchestrator.get_status(),
            "execution_history": self._history,
        }

    def _print_results(self, result: Dict[str, Any]):
        print(f"\n  Total Steps:       {result['total_steps']}")
        print(f"  Messages Sent:     {len(result['message_log'])}")
        print(f"  Blackboard Keys:   {len(result['blackboard'])}")
        print(f"\n  Agent Final States:")
        for aid, state in result["agent_states"].items():
            print(f"    {aid:20s} | status: {state['status']:10s} | "
                  f"tasks: {state['tasks_done']}")
        print(f"\n  Blackboard Contents:")
        for key, value in result["blackboard"].items():
            val_str = str(value)[:80]
            print(f"    {key:40s} -> {val_str}")
        print()
