# Architecture

## Diagram

```mermaid
flowchart TD
    A[main.py: Entry] --> B{Mode selection}
    B -->|Ask mode| C[InterviewRunner]
    B -->|Plan/Execute mode| D[Researcher.research()]
    C --> E[Spec.verify()]
    E --> F{Spec verified?}
    F -->|No| C
    F -->|Yes| D
    D --> G[PlanningMixin._plan()]
    G --> H{Research replan needed?}
    H -->|Yes| D
    H -->|No| I[DAG]
    I --> J[DAGExecutor.execute()]
    J --> K{Failed step?}
    K -->|Yes| L[repair.py: repair failed steps]
    L -->|Under MAX_ATTEMPTS| J
    K -->|No| M[verify_plan()]
    M --> N{Verification pass?}
    N -->|No| L
    N -->|Yes| O[ApprovalGate.ask()]
    O --> P{Human approve?}
    P -->|No/Timeout| Q[Fail closed]
    P -->|Yes| R[run_finalization.py: Live execution]
    R --> S{Verify live result?}
    S -->|No| T[rollback / repair loop]
    T --> R
    S -->|Yes| U[DagStore.learn()]
    U --> V[learn_cycle.py / lifecycle.py]
    V --> W[Skill lifecycle: candidate→validated→trusted]
    I -.->|Adapt past workflows| X[adapt_dag / compose_dags]
    O -.->|Clef intent routing & validation| Y[clef_router.py / clef_dag.py / clef_validate.py]
    J -.->|Resource & call caps| Z[governor.py]
    J -.->|Crash-resume state| AA[checkpoint.py]
    C -.->|Ask-mode interview| AB[interview.py]
    U -.->|Persist DAG| AC[dag_store.py]
```

## How it works

Aidon executes a user's goal through a staged, verification-driven loop that keeps autonomy bounded by human consent and code-level evidence. The entry point in `main.py` hands the goal to `GoalRunner.run()`, which first selects an execution mode. In Ask mode, `InterviewRunner` conducts a guided conversation that produces a `Spec`, which `Spec.verify()` must validate before the flow proceeds; if the spec is incomplete, the interview loops back until it is. In the default Plan/Execute mode, `Researcher.research()` gathers facts with sources via web search, YouTube, and hybrid recall over stored episodes and knowledge, feeding that context into `PlanningMixin._plan()`. Planning can replan through research iteratively until the plan stabilizes, then materializes as a `DAG` of steps with deliverables and acceptance criteria. The `DAGExecutor` runs those steps inside an isolated `Sandbox`, dispatching through `ToolRegistry` and `Tool` definitions. After each step, `verify_plan()` checks deliverables against code-based criteria rather than model assertions; only failed steps are sent to `repair.py`, and repairs are bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `run_types.py`. Once verification passes, `ApprovalGate.ask()` presents a single decision card to the human; it fails closed on timeout, and only approved steps proceed to live execution in `run_finalization.py`, which itself re-verifies and rolls back on failure. Successful runs feed `DagStore.learn()` and the idle `learn_cycle.py`/`lifecycle.py` pipeline, where new tools and skills adopt through a candidate-to-validated-to-trusted gate before entering future plan prompts. Supporting seams include `governor.py` for fail-closed resource caps, `checkpoint.py` for crash-resume state, and the Clef routing/validation files for intent-based workflow selection.