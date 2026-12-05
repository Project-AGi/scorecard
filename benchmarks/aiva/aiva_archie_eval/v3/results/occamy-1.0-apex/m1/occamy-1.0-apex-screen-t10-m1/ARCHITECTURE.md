# Architecture

## Diagram

```mermaid
flowchart TD
    A[src/system/main.py] --> B[src/agentic/loop.py GoalRunner]
    B --> C{Mode selection}
    C -->|Ask| D[src/agentic/interview.py InterviewRunner]
    D --> E[src/agentic/spec.py Spec]
    E -->|Verified spec| B
    C -->|Plan| F[src/agentic/planning.py PlanningMixin]
    C -->|Execute| F
    B --> G[src/agentic/research.py Researcher]
    G --> H[src/agentic/dag.py DAG]
    F --> H
    H --> I[src/agentic/plan_run.py PlanRunMixin]
    I --> J[src/agentic/dag_executor.py DAGExecutor]
    J --> K[src/capabilities/sandbox.py Sandbox]
    K --> L[src/agentic/verify.py verify_plan]
    L --> M{Verification pass?}
    M -->|Fail - repair step| J
    M -->|Pass within 3 attempts| N[src/interface/approval.py ApprovalGate]
    N --> O{Human approves within timeout?}
    O -->|No / timeout| P[Fail closed]
    O -->|Yes| Q[src/agentic/dag_executor.py DAGExecutor]
    Q --> K
    Q --> R[src/agentic/verify.py verify_plan]
    R --> S{Live verification pass?}
    S -->|Fail| T[Rollback]
    S -->|Pass| U[src/agentic/dag_store.py DagStore]
    U --> V[src/agentic/learn_cycle.py run_learn_cycle]
    V --> W[src/capabilities/plugins.py PluginRegistry]
    W --> X[src/capabilities/skill_lifecycle.py LifecycleStore]
    X --> Y{Skill adopted?}
    Y -->|candidate to validated to trusted| W
    Y -->|Adopt or skip| Z[Completion]
    U --> AA[src/agentic/dag.py adapt_dag]
    AA --> F
    B --> BB[src/memory/memory.py Memory]
    BB --> B
    style P fill:#f9f,stroke:#333
    style Z fill:#bbf,stroke:#333
```

## How it works

Aidon takes a single natural-language goal and runs it through a staged, human-governed loop implemented primarily in `src/agentic/loop.py` (`GoalRunner`). The entry point `src/system/main.py` wires together the model client, sandbox, approval gate, and memory, then hands the goal to the runner. First, a mode decision branches the flow: Ask mode routes through `src/agentic/interview.py` and `src/agentic/spec.py` to produce a verified specification before any planning; Plan mode is the default; Execute mode skips straight to execution. The agent then recalls relevant past episodes and knowledge via `src/memory/memory.py`, runs factual research through `src/agentic/research.py`, and compiles a directed acyclic plan in `src/agentic/dag.py` rather than a loose step list.

Execution runs inside `src/capabilities/sandbox.py`, with `src/agentic/dag_executor.py` honoring dependencies and checkpoints, and `src/agentic/plan_run.py` coordinating repair loops. Every step is checked by code in `src/agentic/verify.py`; only failed steps are repaired, capped at three attempts, which closes the inner cycle back to the sandbox. Before anything goes live, `src/interface/approval.py` presents a single decision card that fails closed on timeout. Approved steps execute in live mode, are re-verified, and roll back on failure. Finally, `src/agentic/dag_store.py` persists the DAG and `src/agentic/learn_cycle.py` alongside `src/capabilities/plugins.py` and `src/capabilities/skill_lifecycle.py` mature new tools through a candidate to validated to trusted lifecycle, so similar future goals adapt existing workflows instead of replanning from scratch.