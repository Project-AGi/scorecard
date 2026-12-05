# Architecture

## Diagram

```mermaid
flowchart TD
    A[main.py: entry point] --> B[loop.py: GoalRunner.run]
    B --> C{Mode selection}
    C -->|Plan / Execute| D[planning.py: _plan]
    C -->|Ask| E[interview.py: InterviewRunner]
    E --> F[spec.py: Spec.verify]
    F --> D
    G[memory.py: Memory.recall] -.->|episodic & knowledge recall| D
    D --> H[dag.py: DAG construction]
    H --> I[adapt.py: adapt_dag]
    I --> H
    H --> J[verify.py: verify_plan]
    J --> K{Code verification pass?}
    K -->|no| D
    K -->|yes| L[plan_run.py: _execute_plan]
    L --> M[dag_executor.py: DAGExecutor.execute]
    M --> N[sandbox.py: Sandbox.run]
    N --> O[tools.py: ToolRegistry.call]
    O --> N
    N --> P{Step verified?}
    P -->|no, attempts < 3| Q[repair.py: repair failed step]
    Q --> N
    P -->|yes| R{Model verifier enabled?}
    R -->|optional second opinion| S[verifier_model.py]
    S --> P
    R -->|skip| P
    P -->|all steps done| T[approval.py: ApprovalGate.ask]
    T --> U{Human decision}
    U -->|approve| V[Live execution phase]
    U -->|reject / timeout| W[rollback on failure]
    W --> L
    V --> X[run_finalization.py: RunFinalizationMixin]
    X --> Y[dag_store.py: DagStore.learn]
    Y --> Z[learn_cycle.py: run_learn_cycle]
    Z --> AA[skill_lifecycle.py: LifecycleStore]
    AA --> AB[plugins.py: PluginRegistry.adopt]
    AB --> B
    AC[governor.py: Governor] -.->|fail-closed budget caps| B
    AC -.->|fail-closed budget caps| L
```

## How it works

Aidon executes a user's natural-language goal through a closed loop that separates planning, verification, human approval, and live execution. `main.py` hands the goal to `GoalRunner.run` in `loop.py`, which first resolves the operating mode. In Ask mode, `InterviewRunner` in `interview.py` conducts a guided interview that produces a `Spec` validated by `spec.py`; Plan and Execute modes skip this and proceed directly to planning. The planner in `planning.py` builds a directed acyclic graph via `dag.py`, optionally generalizing a previously stored workflow with `adapt.py` and enriching the context by recalling relevant episodes and knowledge from `memory.py`. Before any execution, `verify.py` runs code-based criteria checks against the planned deliverables; failure replans the DAG rather than asserting correctness.

Execution is coordinated by `plan_run.py` and carried out by `dag_executor.py`, which runs steps inside `sandbox.py` using `tools.py` for sandbox-native operations. Each step is verified by code, and only failed steps are repaired, up to three attempts. An optional model-based second opinion in `verifier_model.py` can supplement the code checks. Once the sandbox phase completes, `approval.py`'s `ApprovalGate` presents a single decision card to the human; it fails closed on timeout, and rejection rolls the run back to re-execution. Approved plans then move to the live phase, after which `run_finalization.py` persists the DAG through `dag_store.py`. The idle `learn_cycle.py` consolidates the skill library, and `skill_lifecycle.py` together with `plugins.py` promote candidate tools and skills through a candidate-to-trusted lifecycle. Throughout the run, `governor.py` enforces file-based call, token, and learn caps that fail closed, ensuring the agent's autonomy never exceeds its configured limits.