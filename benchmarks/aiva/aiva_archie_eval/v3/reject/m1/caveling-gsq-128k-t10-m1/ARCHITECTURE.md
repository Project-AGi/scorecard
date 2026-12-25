# Architecture

## Diagram

```mermaid
flowchart TD
    U[User goal] --> M{Mode}
    M -->|Ask mode| I[InterviewRunner / InterviewRunner in agentic/interview.py]
    M -->|Spec sheet| S[Spec parser in agentic/spec.py]
    M -->|Execute mode| R
    I --> S
    S --> R[Research and hybrid recall: agentic/research.py + memory/]
    R --> P[Planning: agentic/planning.py PlanningMixin]
    P --> D[DAG construction: agentic/dag.py DAG]
    D --> E[Execute via agentic/dag_executor.py DAGExecutor]
    E --> SB[Sandbox: capabilities/sandbox.py Sandbox]
    SB --> TR[Tool registry: capabilities/tools.py ToolRegistry]
    TR --> V{Verify: agentic/verify.py verify_plan}
    V -->|failed step| Rep{Repair attempts}
    Rep -->|under limit| D
    Rep -->|limit reached| R2[Run report / stop]
    V -->|pass| A{Approval gate: interface/approval.py ApprovalGate}
    A -->|rejected| R2
    A -->|approved| Live[Live execution]
    Live --> V
    V -->|live pass| Learn[Learn: agentic/dag_store.py DagStore, agentic/learn_cycle.py, capabilities/skill_lifecycle.py LifecycleStore, memory/memory.py Memory]
    Learn --> Done[Run complete]
    A -->|timeout| Fail[Fail closed]
```

## How it works

Aidon takes a single plain-language goal and drives it through interview/spec, research and memory recall, planning into a DAG, sandbox execution, code-based verification, human approval, live execution, and learn/persist. Entry point is `src/system/main.py` (`main(argv)`), which wires config (`config.py`), CLI parser/webui launch, a `GoalRunner` (`agentic/loop.py`), memory via `runtime.py`/`Memory` (`memory/memory.py`), a `Sandbox` (`capabilities/sandbox.py`), `ToolRegistry` (`capabilities/tools.py`), and an `ApprovalGate` (`interface/approval.py`). `GoalRunner.__init__` composes planning, execution, tool dispatch, run finalization, run support, and interview mixins from `agentic/`.

Mode selection decides between Ask mode (`InterviewRunner.start_from_message` turns chat answers into a verified `Spec` via `spec.py`), a spec sheet, or straight-through Execute mode. Research uses `Researcher` (`agentic/research.py`) with hybrid memory recall (`Memory.recall` / `recall_both`). Planning produces steps/deliverables/criteria as a DAG (`agentic/dag.py`), with adaptation (`agentic/adapt.py`) reusing past workflows. Execution runs nodes via `DAGExecutor` (`agentic/dag_executor.py`) with crash-resume checkpoints, delegating commands to the Sandbox/ToolRegistry. Verification (`verify.py`) checks evidence by code, with an optional model second opinion. Failed steps repair up to the attempt limit (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`), then approval gates live action with fail-closed timeout; approved work executes live and re-verifies, then persists the DAG and skills (`dag_store.py`, `learn_cycle.py`, `skill_lifecycle.py`, memory). Nothing unproven goes live.