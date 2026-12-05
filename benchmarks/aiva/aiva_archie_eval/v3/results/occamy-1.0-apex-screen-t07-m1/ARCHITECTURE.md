# Architecture

## Diagram

```mermaid
flowchart TD
    A[system/main.py: main] --> B[system/runtime.py: _make_governor / _make_memory]
    B --> C[agentic/loop.py: GoalRunner.run]
    C --> D{Mode Selection}
    D -->|Ask Mode| E[agentic/interview.py: InterviewRunner.start_from_message]
    E --> F[agentic/spec.py: Spec.verify]
    F --> G[agentic/planning.py: PlanningMixin._plan]
    D -->|Plan Mode| G
    D -->|Execute Mode| G
    G --> H[agentic/research.py: Researcher.research]
    H --> I[agentic/dag.py: DAG]
    I --> J{Adapt from Experience?}
    J -->|Yes| K[agentic/adapt.py: adapt_dag]
    J -->|No| I
    K --> I
    I --> L[agentic/plan_run.py: PlanRunMixin._execute_plan]
    L --> M[agentic/dag_executor.py: DAGExecutor.execute]
    M --> N[capabilities/sandbox.py: Sandbox.run]
    N --> O[capabilities/tools.py: ToolRegistry.call]
    M --> P{Verification Pass?}
    P -->|No| Q[Repair Loop MAX_ATTEMPTS]
    Q --> M
    P -->|Yes| R[interface/approval.py: ApprovalGate.ask]
    R --> S{Human Decision}
    S -->|Approve| T[Live Execution]
    S -->|Reject| G
    S -->|Timeout| R
    T --> U[agentic/verify.py: verify_plan]
    U --> V[agentic/dag_store.py: DagStore.learn]
    V --> W[agentic/learn_cycle.py: run_learn_cycle]
    W --> X[agentic/run_finalization.py: RunFinalizationMixin]
    X --> Y[Goal Complete]
```

## How it works

Aidon is an autonomous AI agent that takes a plain-language goal and executes it end-to-end with safety guards at every stage. The entry point is `system/main.py`, which constructs the runtime environment, creates a `Governor` for resource caps, initializes `Memory` (SQLite + FAISS with Qdrant fallback), and instantiates a `GoalRunner`.

The goal loop begins with **mode selection**. In Ask mode, `InterviewRunner` interviews the user to produce a verified `Spec`; in Plan mode (default) or Execute mode, the flow proceeds directly to planning. The `PlanningMixin._plan` method constructs the plan, optionally enriched by `Researcher.research`, which fetches real facts with sources rather than relying on model assertions.

The plan is represented as a `DAG` (directed acyclic graph) of steps with dependencies, deliverables, and acceptance criteria. If a similar past workflow exists in the DAG library, `adapt_dag` in `adapt.py` adapts it to the new goal instead of regenerating from scratch.

Execution happens inside an isolated `Sandbox` via `DAGExecutor.execute`, which supports crash-resume checkpoints. Tools are dispatched through `ToolRegistry.call`. Failed steps are repaired in a loop capped at `MAX_ATTEMPTS`. Before any live action, `ApprovalGate.ask` presents a decision card to the human; it fails closed on timeout. Approved actions execute live, with verification by code and rollback on failure.

After completion, successful workflows are persisted via `DagStore.learn`, and the idle `run_learn_cycle` consolidates the skill library. The `Governor` enforces file-based caps on calls, tokens, and learn events, failing closed when limits are reached.