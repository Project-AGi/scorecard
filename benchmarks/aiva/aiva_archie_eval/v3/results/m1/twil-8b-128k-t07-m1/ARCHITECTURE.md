# Architecture

## Diagram

```mermaid
flowchart TD
    A[User Goal] --> B[GoalRunner (loop.py)]
    B --> C{Mode Selection?}
    C -->|Ask mode| D[InterviewRunner (interview.py)]
    C -->|Plan mode| E[PlanningMixin (planning.py)]
    D --> F[Verified Spec]
    E --> F
    F --> G[AdaptDAG (adapt.py)]
    G --> H[DAG (dag.py)]
    H --> I[DAGExecutor (dag_executor.py)]
    I --> J[Sandboxed Execution (sandbox.py & tools.py)]
    J --> K[ApprovalGate (approval.py)]
    K --> L{Approve?}
    L -->|Approve| M[Live Execution (sandbox.py & tools.py)]
    L -->|Reject/Timeout| N[Fail Closed]
    M --> O[Verification (verify.py)]
    O --> P{Success?}
    P -->|Success| Q[Save DAG (DagStore)]
    P -->|Failure| R[Repair DAG (adapt.py)]
    R --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
```

## How it works

Aidon's architecture centers on a single goal execution loop orchestrated by `GoalRunner` in `src/agentic/loop.py`. When a user provides a natural language goal, `GoalRunner` first determines whether to enter Ask mode (guided interview) via `InterviewRunner` in `src/agentic/interview.py` or proceed directly to planning in Plan mode. In Ask mode, the interview produces a verified specification; in Plan mode, the goal is processed immediately.

Planning uses `PlanningMixin` in `src/agentic/planning.py` to construct a directed acyclic graph (DAG) of workflow steps, deliverables, and acceptance criteria. The DAG is then adapted from past experiences using `AdaptDAG` from `src/agentic/adapt.py`, which modifies nodes based on task similarity without human intervention.

Execution occurs through `DAGExecutor` in `src/agentic/dag_executor.py`, which runs steps inside a sandbox defined by `Sandbox` in `src/capabilities/sandbox.py`. Tools are invoked via `ToolRegistry` in `src/capabilities/tools.py`, ensuring isolation. Before any live action, the `ApprovalGate` from `src/interface/approval.py` presents a single decision card to the user. The flow branches at this diamond: approval proceeds to live execution (also using sandbox and tools), while rejection or timeout triggers a fail-closed state.

After live execution, `verify.py` validates deliverables against criteria. On success, the DAG is persisted via `DagStore` in `src/agentic/dag_store.py`. On failure, `adapt.py` repairs the DAG and restarts execution, looping back to sandboxed execution. This loop respects the maximum attempt limits (3 attempts for failed steps). Throughout, memory from `src/memory/memory.py` records facts, experiences, and embeddings for future adaptation and recall. Skills and plugins from `src/capabilities/plugins.py` and `src/agentic/skill_lifecycle.py` are tested in sandbox first, reviewed, and only adopted after human approval, ensuring safety before inclusion in workflows. The architecture thus balances autonomy (plan generation, adaptation, sandbox testing) with human oversight (mandatory approval, verification, and repair loops), producing reusable DAGs that evolve with experience.