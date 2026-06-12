# Algebraic Swarm Intelligence System (ASIS)

A deterministic multi-agent system that coordinates agents through a **Symbolic Algebra of Concepts (SAC)** — agents communicate using algebraic expressions rather than natural language.

## Architecture

```
                        ┌──────────────────────────────────────┐
                        │           Orchestrator                │
                        │  goal decomposition, task dispatch    │
                        └────┬──────┬──────┬──────┬──────┬──────┘
                             │      │      │      │      │
                        ┌────┘ ┌────┘ ┌────┘ ┌────┘ ┌────┘
                        ▼      ▼      ▼      ▼      ▼
                   ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────────┐
                   │Analyst│ │Planner│ │Executor│ │Validator│ │Synthesizer│
                   └──────┘ └──────┘ └──────┘ └──────┘ └──────────┘
                        │      │      │      │      │
                        └──────┴──┬───┴──────┴──┬───┘
                                  │              │
                           ┌──────▼────┐   ┌────▼──────┐
                           │  Channel   │   │ Blackboard │
                           │ (message   │   │ (shared    │
                           │  routing)  │   │  storage)  │
                           └───────────┘   └────────────┘
```

The system is completely **deterministic** — the same goal expression always produces the same result. No randomness, no async, no network calls.

## Algebraic Expression System

Every concept in the system is an algebraic expression. Expressions use operators inspired by process algebra and linear logic:

| Operator | Symbol | Meaning | Python |
|----------|--------|---------|--------|
| Compose | `⊗` | Sequential: A then B | `a @ b` or `a.compose(b)` |
| Union | `⊕` | Parallel: A and B | `a \| b` or `a.union(b)` |
| Negate | `¬` | Absence: not A | `~a` or `a.negate()` |
| Project | `π` | Extract sub-concept | `a.project("field")` |
| Inject | `ι` | Embed into context | `a.inject(b)` |
| Bind | `β` | Parameterize | `a.bind(key="val")` |
| Reduce | `ρ` | Simplify | `a.reduce()` |
| Transform | `τ` | Cross-domain map | `a.transform(b)` |
| Guard | `γ` | Conditional | `a.guard(condition)` |
| Fixpoint | `μ` | Iterate to stable | `a.fixpoint()` |

## Agents

| Agent | Role | Handles |
|-------|------|---------|
| **Orchestrator** | Goal decomposition, task dispatch, result synthesis | GOAL, STATE, DOMAIN |
| **Analyst** | Extracts structure, identifies patterns | ENTITY, RELATION, PROPERTY |
| **Planner** | Builds ordered action sequences | ACTION, GOAL |
| **Executor** | Runs domain-specific actions | ACTION, ENTITY |
| **Validator** | Checks constraints, validates results | CONSTRAINT, PROPERTY |
| **Synthesizer** | Combines all results into final output | All categories |

## Domains

- **software** — codebase, module, api, bug, feature, deploy, test, performance
- **research** — dataset, hypothesis, model, experiment, statistical significance
- **operations** — resource, task, schedule, workflow, deadline, budget

## Project Structure

```
algebraic_swarm/
├── main.py                  # Entry point with 5 demo scenarios
├── config.py                # System configuration constants
├── swarm.py                 # Swarm controller — orchestration loop
├── core/
│   ├── algebra.py           # Symbolic Algebra of Concepts (Expression, C builder)
│   ├── types.py             # Core types (ConceptAtom, Operator, AgentRole, etc.)
│   ├── expression.py        # Re-exports of algebra module
│   └── registry.py          # Central registry for agents, rules, domains
├── agents/
│   ├── base.py              # Abstract base agent with processing loop
│   ├── orchestrator.py      # Goal decomposition and task dispatch
│   ├── analyst.py           # Entity/relation/property analysis
│   ├── planner.py           # Action sequence planning
│   ├── executor.py          # Action execution with registered handlers
│   ├── validator.py         # Constraint satisfaction and validation
│   └── synthesizer.py       # Final result synthesis
├── communication/
│   ├── channel.py           # Priority-queue message channel
│   ├── blackboard.py        # Versioned shared knowledge store
│   └── message.py           # AlgebraicMessage type definition
├── rules/
│   ├── engine.py            # Forward-chaining rule engine
│   ├── inference.py         # Inference utilities (extract goals, actions, etc.)
│   └── transforms.py        # Built-in algebraic transformation rules
└── domains/
    ├── software.py           # Software engineering concepts and rules
    ├── research.py           # Research domain concepts and rules
    └── operations.py         # Operations/logistics domain concepts and rules
```

## Quick Start

```bash
# Run all demo scenarios
python main.py

# The output includes:
#   1. Algebraic expression showcase
#   2. Software engineering — ship a feature
#   3. Research — prove a hypothesis
#   4. Cross-domain — build a research platform
#   5. Deterministic trace inspection
```

## Usage

```python
from swarm import Swarm
from core.algebra import C

# Create swarm instance
swarm = Swarm(verbose=True)
swarm.initialize(domains=["software"])

# Build a goal expression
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

# Run the swarm
swarm.set_goal(goal)
result = swarm.run(max_steps=50)

# Inspect results
print(result["total_steps"])
print(result["blackboard"])
for msg in result["message_log"]:
    print(f"[{msg['type']}] {msg['from']} -> {msg['to']}: {msg['expr']}")
```

## Expression API

```python
from core.algebra import C

# Create concepts by category
C.entity("user", domain="software")
C.action("deploy")
C.prop("performant")
C.constraint("deadline")
C.goal("ship_feature")
C.state("ready")
C.relation("depends_on")

# Algebraic operators
a @ b           # compose (⊗) — sequential
a | b           # union (⊕) — parallel
~a              # negate (¬) — absence
a.project("x")  # project (π)
a.transform(b)  # transform (τ) — cross-domain
a.guard(c)      # guard (γ) — conditional
a.bind(k=v)     # bind (β) — parameterize
a.fixpoint()    # fixpoint (μ) — iterate to stable

# Expression properties
expr.atoms()        # all atomic concepts
expr.categories()   # concept categories present
expr.domains()      # domains referenced
expr.depth()        # tree depth
expr.serialize()    # deterministic string form
```

## Extending

### Add a new agent

1. Create `agents/my_agent.py` inheriting from `BaseAgent`
2. Implement `process()` and `generate_responses()`
3. Register in `swarm.py`'s `initialize()` method

### Add a new domain

1. Create `domains/my_domain.py`
2. Define `ConceptAtom`s with appropriate categories
3. Create domain-specific rules (subclass `RuleSpec`)
4. Call `register_my_domain()` during swarm initialization

### Add a new rule

```python
from core.registry import RuleSpec
from core.algebra import Expression

def my_pattern(expr: Expression) -> bool:
    return expr.operator == Operator.COMPOSE

def my_transform(expr: Expression, ctx: dict) -> Expression:
    return expr  # transformation logic here

rule = RuleSpec(
    rule_id="MY001",
    name="my_rule",
    priority=30,
    pattern=my_pattern,
    transform=my_transform,
    target_roles=(AgentRole.PLANNER,),
)

Registry.get().register_rule(rule)
```

## Configuration

Edit `config.py` to tune:
- `MAX_RULE_ITERATIONS` — rule engine depth
- `MAX_EXECUTION_STEPS` — max swarm steps
- `IDLE_THRESHOLD` — consecutive idle steps before termination
- `VERBOSITY_LEVEL` — 0 silent, 1 normal, 2 verbose, 3 debug
- `AVAILABLE_DOMAINS` — registered domain names
- `ENABLE_NORMALIZATION` / `ENABLE_ALGEBRAIC_LAWS` — algebraic normalization

## Design Principles

- **Deterministic** — same input → same output, always
- **Offline** — no network calls, no external dependencies
- **Algebraic** — communication via symbolic expressions, not natural language
- **Composable** — expressions form trees that compose via algebraic operators
- **Traceable** — full message log and blackboard history for debugging
