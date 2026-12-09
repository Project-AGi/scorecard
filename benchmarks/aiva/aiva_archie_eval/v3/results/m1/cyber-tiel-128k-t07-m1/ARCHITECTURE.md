# Architecture

## Diagram

```mermaid
flowchart TD
    A[system/main.py entry] --> B[agentic.loop GoalRunner]
    B --> C{Choose mode<br/>Plan / Ask / Execute?}
    C -->|Ask| D[agentic.interview InterviewRunner]
    C -->|Attached spec sheet| E[agentic.interview load_attached_spec]
    C -->|Plan or Execute| F[goal + optional Spec]
    D --> G[agentic.spec Spec]
    E --> G
    G --> H[agentic.planning PlanningMixin._plan]
    F --> H
    H --> I[agentic.dag DAG]
    I --> J{Adapt saved workflow<br/>from recall?}
    J -->|yes| K[agentic.adapt adapt_dag / compose_dags]
    J -->|no| I
    K --> I
    I --> L[agentic.plan_run PlanRunMixin._execute_plan]
    L --> M[agentic.dag_executor DAGExecutor]
    M --> N[agentic.dag DAGNode steps]
    N --> O[capabilities.sandbox Sandbox]
    N --> P[capabilities.tools ToolRegistry]
    N --> Q[capabilities.plugins PluginRegistry]
    Q --> R[capabilities.skill_lifecycle SkillLifecycleStore]
    O --> S[agentic.verify verify.py]
    P --> S
    R --> S
    S --> T{Verify passed?<br/>repair failed steps}
    T -->|no, attempts left<br/>MAX_ATTEMPTS / MAX_PLAN_REPAIRS| L
    T -->|yes| U[interface.approval ApprovalGate]
    U --> V{Human approve?<br/>fail-closed on timeout}
    V -->|reject| W[rollback / stop]
    V -->|approve| X[live approved steps]
    X --> S
    X --> Y[learn: persist DAG + skills]
    Y --> Z[agentic.dag_store DagStore]
    Y --> AA[agentic.learn_cycle run_learn_cycle]
    Z --> AB[agentic.adapt adapt_experience]
    AB --> J
    AA --> AC[capabilities.skill_lifecycle governor_check]
    B --> AD[agentic.governor Governor]
    AD --> AE{Caps exceeded?<br/>fail closed}
    AE -->|yes| W
    AE -->|no| B
    B --> AE
    H --> AF[agentic.planning _research_and_replan]
    AF --> AG[agentic.research Researcher]
    AG --> H
    B --> AH[agentic.loop run_react<br/>tool dispatch loop]
```

## How it works

Aidon is built around a single goal-execution loop in `agentic.loop`, whose `GoalRunner` ties together the model client, an isolated sandbox, an approval gate, memory, and the plugin/tool system. The entry point in `system/main.py` wires these pieces together and hands control to the loop.

The flow begins with mode selection: `Plan` (the default), `Ask`, or `Execute`. In `Ask` mode, `agentic.interview` runs a guided conversation that produces a verified `agentic.spec`; an attached spec sheet can supply the same spec directly. Whether produced by interview or passed straight through, the spec together with the goal feeds plan construction in `agentic.planning`, which assembles steps, deliverables, and acceptance criteria as a `agentic.dag` rather than a loose list.

Before executing, the plan can be adapted from recalled workflows. Memory recall over past episodes and knowledge yields saved DAGs, which `agentic.adapt` and `agentic.dag` reshape to the new goal, and `agentic.dag_store` persists completed DAGs for later reuse.

Execution runs through `agentic.plan_run` into `agentic.dag_executor`, which walks the DAG's nodes respecting dependencies and crash-resume checkpoints, using `capabilities.sandbox` for isolation and `capabilities.tools` as the only tools the loop executes. Skills and plugins flow through `capabilities.plugins` and `capabilities.skill_lifecycle`. Every result is checked by `agentic.verify`, which inspects evidence rather than trusting assertions. Failed steps are repaired up to a bounded number of attempts, forming a repair loop. Only verified results reach `interface.approval`, where a human approves a single decision card before any live action, failing closed on timeout. Approved actions run, re-verify, and can roll back on failure. Finally, the `agentic.learn_cycle` persists the DAG and skills, and a `Governor` enforces file-based caps that fail closed.

Diagram node labels name the real components or files. The goal runs through `system/main.py` into `agentic.loop GoalRunner`, which selects a mode and, in Ask mode, drives `agentic.interview InterviewRunner` (or `load_attached_spec` for an attached sheet) to produce a `agentic.spec Spec`. The spec or goal feeds `agentic.planning PlanningMixin._plan`, which builds a `agentic.dag DAG`. Recall can adapt a saved workflow via `agentic.adapt adapt_dag / compose_dags` back into the DAG, and the learned DAG library, stored in `agentic.dag_store DagStore`, feeds `agentic.adapt adapt_experience` for future plans. The DAG's nodes run through `agentic.plan_run PlanRunMixin._execute_plan` into `agentic.dag_executor DAGExecutor`, which drives `agentic.dag DAGNode` steps against `capabilities.sandbox Sandbox`, `capabilities.tools ToolRegistry`, and `capabilities.plugins PluginRegistry` (with `capabilities.skill_lifecycle SkillLifecycleStore`). Outputs are checked by `agentic.verify`; failures loop back for repair up to `MAX_ATTEMPTS`/`MAX_PLAN_REPAIRS`. Verified results reach `interface.approval ApprovalGate`, whose human decision gates live execution; approved steps re-verify, and everything learned is persisted via `DagStore` and `agentic.learn_cycle run_learn_cycle`. A `agentic.governor Governor` enforces caps that fail closed.