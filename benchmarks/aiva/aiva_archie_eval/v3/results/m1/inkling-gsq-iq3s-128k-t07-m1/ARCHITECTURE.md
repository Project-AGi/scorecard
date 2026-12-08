# Architecture

## Diagram

```mermaid
flowchart TD
    A[User goal] --> B{Mode}
    B -->|Ask| C[InterviewRunner]
    B -->|Plan| D[PlanningMixin]
    B -->|Execute| D
    C --> E[Spec]
    E --> D
    D --> F[Researcher]
    F --> D
    D --> G[DAG]
    G --> H[DAGExecutor]
    H --> I[Sandbox / ToolRegistry]
    I --> H
    H --> J{verify_plan}
    J -->|fail, attempts left| K[Repair]
    K --> H
    J -->|pass| L{ApprovalGate}
    L -->|reject / timeout| M[Stop and report]
    L -->|approve| N[Live execution]
    N --> O{Live verify}
    O -->|fail| P[Rollback / report]
    O -->|pass| Q[Learn]
    Q --> R[DagStore / skill lifecycle]
```

## How it works

Aidon is an autonomous goal-execution agent. The entry point is `src/system/main.py` (`main(argv)`), which parses the command line (`cli_parser.build_parser`), builds the runtime (`src/system/runtime.py`: `_make_governor`, `_make_memory`, `_make_web_researcher`, `_run_sandbox`, `_cli_gate`), and hands the goal to `GoalRunner` in `src/agentic/loop.py`. `GoalRunner` is the orchestrator: it is composed of mixins — `PlanningMixin` (plan construction, research replanning), `PlanRunMixin` (`_execute_plan`), `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, `CapabilityInterviewMixin`, plus `ElapsedTimer`. Its docstring states the loop: plan, execute in sandbox, verify, approve, learn.

The flow starts with mode selection. Plan mode is the default; Ask mode runs `InterviewRunner` (`src/agentic/interview.py`), which interviews the user and produces a verified `Spec` (`src/agentic/spec.py`), optionally from an attached spec sheet. Execute mode skips the interview. Research and recall come next: `Researcher` (`src/agentic/research.py`) fetches facts with sources, and memory recall (`src/memory/memory.py`, backed by SQLite+FAISS or Qdrant via `src/memory/stores.py`) supplies past episodes and knowledge. The planner (`PlanningMixin._plan`) turns the goal, spec, research context, and skill context into a plan; `_research_and_replan` loops back when research is needed.

The plan is represented as a DAG (`src/agentic/dag.py`: `DAG`, `DAGNode`, `validate`, `topological_order`, `to_plan_steps`). `DAGExecutor` (`src/agentic/dag_executor.py`) executes it with crash-resume checkpoints, either sequentially or in parallel (`execute_parallel`), dispatching each step through the sandbox (`src/capabilities/sandbox.py`) and the tool registry (`src/capabilities/tools.py`). After execution, `verify_plan` (`src/agentic/verify.py`) checks deliverables and criteria by code; failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`), looping back to execution. Only after verification passes does the work reach the `ApprovalGate` (`src/interface/approval.py`): the human decides before any live action, and the gate fails closed on timeout. On approval, live execution proceeds; on failure it rolls back or reports. Finally, the run is learned: the DAG is persisted via `DagStore` (`src/agentic/dag_store.py`), skills follow the candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), and the idle learn cycle (`src/agentic/learn_cycle.py`) consolidates the skill library. Saved workflows can be recalled and adapted to similar goals (`src/agentic/adapt.py`), reducing repeated planning work.

The governor (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns per conversation, failing closed. Memory is hybrid: SQLite+FAISS preferred, Qdrant optional, with EmbeddingGemma embeddings and keyword sparse vectors. The whole architecture is built around one principle: nothing unproven goes live — work runs in a sandbox first, is verified by code, and only failed steps are repaired, with human approval gating every consequential action.