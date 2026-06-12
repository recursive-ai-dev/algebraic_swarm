"""
Entry point for the Algebraic Swarm Intelligence System.
Demonstrates the system with multiple domain-specific scenarios.
"""

from core.algebra import Expression, C
from core.types import ConceptCategory
from swarm import Swarm


def demo_software_engineering():
    """
    Scenario: Ship a new feature with performance constraints.

    Goal expression:
      ship_feature ⊗ (feature ⊕ api) ⊗ γ(latency_budget, deploy)

    This decomposes into:
      analyze(feature, api) -> plan(ship_feature) ->
      execute(implement) -> validate(latency_budget) -> synthesize
    """
    print("\n" + "#" * 60)
    print("  DEMO 1: SOFTWARE ENGINEERING -- Ship Feature")
    print("#" * 60)

    swarm = Swarm(verbose=True)
    swarm.initialize(domains=["software"])

    # Build the goal expression algebraically
    goal = (
        C.goal("ship_feature", "software")
        .compose(
            C.entity("feature", "software")
            .union(C.entity("api", "software"))
        )
        .compose(
            C.action("deploy", "software")
            .guard(C.constraint("latency_budget", "software"))
        )
    )

    swarm.set_goal(goal)
    result = swarm.run(max_steps=50)
    return result


def demo_research():
    """
    Scenario: Prove a hypothesis through experimentation.

    Goal expression:
      prove_hypothesis ⊗ (dataset ⊕ model) ⊗ γ(reproducible, evaluate)
    """
    print("\n" + "#" * 60)
    print("  DEMO 2: RESEARCH -- Prove Hypothesis")
    print("#" * 60)

    swarm = Swarm(verbose=True)
    swarm.initialize(domains=["research"])

    goal = (
        C.goal("prove_hypothesis", "research")
        .compose(
            C.entity("dataset", "research")
            .union(C.entity("model", "research"))
        )
        .compose(
            C.action("evaluate", "research")
            .guard(C.constraint("reproducible", "research"))
        )
    )

    swarm.set_goal(goal)
    result = swarm.run(max_steps=50)
    return result


def demo_multi_domain():
    """
    Scenario: Cross-domain task — build a research platform.
    Combines software engineering AND research concepts.

    Goal expression:
      optimize ⊗ (codebase ⊕ dataset) ⊗ τ(research -> software)
    """
    print("\n" + "#" * 60)
    print("  DEMO 3: CROSS-DOMAIN -- Research Platform")
    print("#" * 60)

    swarm = Swarm(verbose=True)
    swarm.initialize(domains=["software", "research"])

    goal = (
        C.goal("optimize")
        .compose(
            C.entity("codebase", "software")
            .union(C.entity("dataset", "research"))
        )
        .compose(
            C.entity("research_output", "research")
            .transform(C.entity("production_system", "software"))
        )
    )

    swarm.set_goal(goal)
    result = swarm.run(max_steps=50)
    return result


def demo_custom_expressions():
    """
    Demonstrate the algebraic expression system directly.
    """
    print("\n" + "#" * 60)
    print("  DEMO 4: ALGEBRAIC EXPRESSION SHOWCASE")
    print("#" * 60)

    # Basic composition
    e1 = C.action("analyze") @ C.entity("data")  # @ = compose
    print(f"\n  Composition:     {e1}")

    # Union
    e2 = C.prop("secure") | C.prop("performant")  # | = union
    print(f"  Union:           {e2}")

    # Negation
    e3 = ~C.state("error")  # ~ = negate
    print(f"  Negation:        {e3}")

    # Complex nested
    e4 = (
        C.goal("optimize")
        .compose(C.entity("system"))
        .guard(C.constraint("budget") | C.constraint("deadline"))
        .bind(priority="high", team="alpha")
    )
    print(f"  Complex:         {e4}")

    # Projection
    e5 = C.entity("report").project("metrics")
    print(f"  Projection:      {e5}")

    # Transform
    e6 = C.entity("raw_data").transform(C.entity("insights"))
    print(f"  Transform:       {e6}")

    # Fixed point (iterate until stable)
    e7 = C.action("refine").compose(C.entity("model")).fixpoint()
    print(f"  Fixed point:     {e7}")

    # Show properties
    print(f"\n  e4 atoms:        {e4.atoms()}")
    print(f"  e4 categories:   {e4.categories()}")
    print(f"  e4 depth:        {e4.depth()}")
    print(f"  e4 domains:      {e4.domains()}")


def demo_trace_inspection():
    """Show how to inspect the full deterministic trace."""
    print("\n" + "#" * 60)
    print("  DEMO 5: DETERMINISTIC TRACE INSPECTION")
    print("#" * 60)

    swarm = Swarm(verbose=False)
    swarm.initialize(domains=["software"])

    goal = C.goal("fix_bug", "software").compose(
        C.entity("module", "software")
        .union(C.entity("test_suite", "software"))
    )

    swarm.set_goal(goal)
    result = swarm.run(max_steps=30)

    # Inspect message trace
    print(f"\n  Message Trace ({len(result['message_log'])} messages):")
    for i, msg in enumerate(result['message_log']):
        print(f"    {i+1:3d}. [{msg['type']:12s}] "
              f"{msg['from']:20s} -> {msg['to']:20s}")
        expr_str = msg['expr'][:70] if len(msg['expr']) > 70 else msg['expr']
        print(f"         expr: {expr_str}")

    # Inspect agent task counts
    print(f"\n  Agent Task Summary:")
    for aid, state in result['agent_states'].items():
        print(f"    {aid:20s}: {state['tasks_done']} tasks completed, "
              f"step={state['step']}")

    # Inspect blackboard evolution
    print(f"\n  Blackboard History:")
    for key, history in result['blackboard_history'].items():
        print(f"    {key}:")
        for entry in history:
            print(f"      step {entry['step']:3d} by {entry['author']:20s}")


if __name__ == "__main__":
    # Run all demos
    demo_custom_expressions()
    demo_software_engineering()
    demo_research()
    demo_multi_domain()
    demo_trace_inspection()
