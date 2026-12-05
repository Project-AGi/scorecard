# Architecture

Aidon is an autonomous agent whose entire purpose is to take one user-supplied goal and carry it to a verified, human-approved completion — then learn from it. The codebase is organized so that planning, execution, verification, and learning are distinct, testable layers rather than a single tangled script. At the center of the goal-execution flow sits `GoalRunner` in `src/agentic/loop.py`. It is the orchestrator: constructed in `src/system/runtime.py` with a model client, a `Sandbox`, an `ApprovalGate`, memory, plugins, and budgets, and driven by `main.py` in `src/system/main.py`. Every phase below is a real file in the snapshot, and the diagram maps exactly the phases described in the README's seven-step flow.

The architecture enforces a strict separation between *safe* work and *live* work. Everything up to and including sandbox execution is reversible or isolated; the sandbox (`src/capabilities/sandbox.py`) runs commands in an isolated workdir with resource limits, and the only tools the loop executes directly are sandbox-bound (`src/capabilities/tools.py`). Nothing unproven goes live. A separate `ApprovalGate` (`src/interface/approval.py`) sits on the seam between sandbox and live execution and fails closed on timeout. On the memory side, `src/memory/memory.py` with `SQLiteFaissStore`/`QdrantStore` backs both research recall and the learn cycle, so past DAGs and skills can be recalled and adapted.

## Diagram

```mermaid
flowchart TD
    A[main.py] -->|user goal| B[GoalRunner.run]
    B --> C{Choose mode?}
    C -->|Ask| D[InterviewRunner / interview.py]
    C -->|Plan| E[Researcher / research.py + Memory.recall / memory.py]
    C -->|Execute| E
    D --> F[Spec.verify / spec.py]
    F --> E
    E --> G[PlanningMixin._plan / planning.py]
    G --> H{Adapt past DAG?}
    H -->|yes| I[adapt_dag / adapt.py]
    H -->|no| J[DAG / dag.py]
    I --> J
    J --> K[DAGExecutor.execute / dag_executor.py]
    K --> L[Sandbox.run / sandbox.py]
    L --> M[ToolRegistry.call / capabilities/tools.py]
    M --> N{verify_plan / verify.py}
    N -->|fail| O{attempts < 3?}
    O -->|yes| K
    O -->|no| P[ApprovalGate.ask / interface/approval.py]
    N -->|pass| P
    P --> Q{approved?}
    Q -->|yes| R[Live execution]
    Q -->|no| S[Stop / rollback]
    R --> T[DagStore.learn / dag_store.py]
    T --> U[learn_cycle / learn_cycle.py]
    U --> V[LifecycleStore / skill_lifecycle.py]
    V --> W[candidate -> validated -> trusted skill library]
    S --> W
    B -.->|Governor caps, fail-closed / governor.py| K
```

## How it works

The flow begins when `main.py` hands the user's goal to `GoalRunner.run`. First, the runner **chooses a mode** (README step 1). In **Ask mode**, `InterviewRunner` (`interview.py`) conducts a guided interview that produces a `Spec`, which `Spec.verify` validates into a verified spec sheet before any planning happens. In **Plan** or **Execute mode** the flow proceeds straight to research.

Next comes **research and recall** (step 2). `Researcher` (`research.py`) fetches facts with sources, while `Memory.recall` performs hybrid recall over past episodes and knowledge. Successful past workflows can be recalled and **adapted** to the new goal via `adapt_dag` (`adapt.py`), so the agent reuses prior planning instead of starting from scratch.

Then **planning** (step 3): `PlanningMixin._plan` (`planning.py`) builds steps, deliverables, and acceptance criteria as a `DAG` (`dag.py`) — a directed acyclic graph, not a loose list.

**Sandbox execution** (step 4) is driven by `DAGExecutor.execute` (`dag_executor.py`), which supports crash-resume checkpoints, delegating work to `Sandbox.run` (`sandbox.py`) through `ToolRegistry.call` (`tools.py`). After execution, `verify_plan` (`verify.py`) checks deliverables against evidence-based criteria. Only **failed steps** are repaired, and the loop retries each at most 3 times.

Before anything goes live, **human approval** (step 5) is required: `ApprovalGate.ask` (`interface/approval.py`) presents a single decision card and fails closed on timeout. If the human approves, **live execution** (step 6) runs only the approved actions, verifies them, and rolls back on failure. Finally, **learning** (step 7) persists the DAG via `DagStore.learn` (`dag_store.py`) and runs the idle `learn_cycle` (`learn_cycle.py`), where `LifecycleStore` (`skill_lifecycle.py`) advances new skills through the candidate → validated → trusted lifecycle, so only trusted skills enter future plan prompts. Throughout, the `Governor` (`governor.py`) enforces file-based caps on calls, tokens, and learns, failing closed.