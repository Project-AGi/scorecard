# Architecture

Aidon is an autonomous AI agent that turns a single natural-language goal into a verified, executable workflow. Rather than following a fixed script, the agent builds its own plan at runtime: it interviews the user when details are missing, researches facts with sources, constructs a dependency graph of steps, executes each step in an isolated sandbox, verifies the result by code, routes every consequential action through a human approval card, and finally persists the successful workflow plus any new tools or skills it created. The entire loop is budget-gated and fail-closed, so autonomy never outruns consent or resource limits.

The architecture is organized into four layers. The **orchestration layer** (`loop.py`, `plan_run.py`, `planning.py`) drives the goal loop, coordinates planning and repair, and manages the plan lifecycle. The **execution layer** (`dag_executor.py`, `tools.py`, `sandbox.py`) runs steps in isolated workdirs with resource limits, crash-resume checkpoints, and code-based verification. The **governance layer** (`approval.py`, `governor.py`, `verify.py`) enforces human-in-the-loop decisions, attempt caps, and fail-closed policies. The **learning layer** (`dag_store.py`, `learn_cycle.py`, `plugins.py`, `skill_lifecycle.py`) records successful DAGs and manages the candidate → validated → trusted lifecycle for adopted tools and skills. Memory (`memory.py`) and model routing (`model_client.py`, `clef_router.py`) support recall and reasoning throughout. Every component communicates through typed contracts (`Plan`, `Step`, `RunReport`, `Decision`), and the flow only advances when verification and approval gates pass.

## Diagram

```mermaid
flowchart TD
    A[main.py entry] --> B[GoalRunner loop.py]
    B --> C{Mode selection}
    C -->|Ask mode| D[InterviewRunner interview.py]
    D --> E[Spec.verify spec.py]
    E --> F[Verified Spec]
    C -->|Plan / Execute mode| F
    F --> G[Researcher research.py]
    G --> H[PlanningMixin planning.py]
    H --> I[DAG dag.py]
    I --> J{DAG.validate dag.py}
    J -->|invalid / replan| H
    J -->|valid| K[verify_plan verify.py]
    K --> L[ApprovalGate approval.py]
    L --> M{Decision approval.py}
    M -->|reject / timeout| N[Fail closed]
    M -->|approve| O[PlanRunMixin plan_run.py]
    O --> P[DAGExecutor dag_executor.py]
    P --> Q[ToolRegistry tools.py]
    Q --> R[Sandbox sandbox.py]
    R --> S{Verify by code verify.py}
    S -->|fail| T[repair.py]
    T --> U{Max attempts reached? governor.py}
    U -->|no| P
    U -->|yes| V[Rollback / step fail]
    S -->|pass| W[RunFinalizationMixin run_finalization.py]
    W --> X{Live actions pending?}
    X -->|yes| Y[Sandbox/remote live execution]
    X -->|no| Z[Complete]
    Y --> AA[verify.py criteria]
    AA --> S
    W --> BB[DagStore dag_store.py]
    BB --> CC[run_learn_cycle learn_cycle.py]
    CC --> DD[PluginRegistry plugins.py]
    DD --> EE[LifecycleStore skill_lifecycle.py]
    EE --> F
```

## How it works

The flow begins when `main.py` hands the user's goal to `GoalRunner` in `loop.py`. The runner selects a mode: in Ask mode, `InterviewRunner` (`interview.py`) conducts a guided interview that produces a `Spec`, which `Spec.verify` (`spec.py`) validates into a verified requirements sheet; Plan and Execute modes proceed directly with the goal. Next, `Researcher` (`research.py`) gathers facts with sources (web, YouTube) and returns a `ResearchReport`. `PlanningMixin` (`planning.py`) then generates a plan as a `DAG` of `DAGNode` steps (`dag.py`), each with deliverables and dependencies. `DAG.validate` checks the graph; if invalid or a replan is needed, the flow loops back to planning.

A valid plan passes through `verify_plan` (`verify.py`), which checks deliverables and criteria by code. The plan then reaches `ApprovalGate` (`approval.py`), where a human reviews a decision card; rejection or timeout fails the run closed. On approval, `PlanRunMixin` (`plan_run.py`) delegates to `DAGExecutor` (`dag_executor.py`), which respects dependencies and crash-resume checkpoints. Each node executes through `ToolRegistry` (`tools.py`) inside `Sandbox` (`sandbox.py`) with resource limits. After execution, `verify.py` criteria re-validate the result. Failed steps route to `repair.py`, which retries up to the governor's cap (`governor.py`); exceeding the cap triggers rollback. Successful steps reach `RunFinalizationMixin` (`run_finalization.py`), which handles any approved live actions and then persists the workflow via `DagStore` (`dag_store.py`). The idle `run_learn_cycle` (`learn_cycle.py`) evaluates new tools and skills through `PluginRegistry` (`plugins.py`) and `LifecycleStore` (`skill_lifecycle.py`), advancing them through candidate, validated, and trusted states so future goals can recall and adapt them.