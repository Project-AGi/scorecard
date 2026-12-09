# Architecture

## Diagram

```mermaid
flowchart TD
    A[src/system/main.py] --> B[src/agentic/loop.py]
    B --> C{Mode Selection}
    C -->|Ask| D[src/agentic/interview.py]
    C -->|Plan| E[src/agentic/research.py]
    D --> F[src/agentic/spec.py]
    F --> E
    E --> G[src/agentic/planning.py]
    G --> H[src/agentic/dag.py]
    H --> I[src/agentic/dag_executor.py]
    I --> J[src/capabilities/sandbox.py]
    I --> K[src/agentic/verify.py]
    K --> L{Verification Success?}
    L -->|No| M[src/agentic/plan_run.py]
    M --> I
    L -->|Yes| N[src/interface/approval.py]
    N --> O{Approved?}
    O -->|No| P[End]
    O -->|Yes| Q[src/agentic/plan_run.py]
    Q --> R[src/agentic/learn_cycle.py]
    R --> S[src/agentic/dag_store.py]
    R --> T[src/agentic/adapt.py]
    R --> U[src/memory/memory.py]
    B --> V[src/system/model_client.py]
    B --> W[src/agentic/governor.py]
```

## How it works

Aidon's architecture is built around a central goal-execution loop managed by the `GoalRunner` class in `src/agentic/loop.py`. The process begins at `src/system/main.py`, which initializes the runtime and passes control to the runner. Depending on the user's intent, the system enters either Plan mode (default) or Ask mode. In Ask mode, `src/agentic/interview.py` conducts a guided interview to produce a verified specification via `src/agentic/spec.py`.

Once the goal is defined, the agent performs research using `src/agentic/research.py` to gather facts with sources. This context feeds into `src/agentic/planning.py`, which constructs a Directed Acyclic Graph (DAG) of steps in `src/agentic/dag.py`. The DAG represents the workflow, including dependencies and acceptance criteria.

Execution occurs within `src/capabilities/sandbox.py` via `src/agentic/dag_executor.py`. Before any action goes live, the system verifies results using `src/agentic/verify.py`. If verification fails, `src/agentic/plan_run.py` attempts repairs, looping back to execution for up to three times.

A critical safety layer is `src/interface/approval.py`, which presents a decision card to the human operator. No live action proceeds without approval. Upon successful completion, the system enters a learning phase where `src/agentic/learn_cycle.py` persists the DAG to `src/agentic/dag_store.py` and updates `src/memory/memory.py` for future reuse. Throughout this process, `src/system/model_client.py` handles AI inference, while `src/agentic/governor.py` enforces usage caps.