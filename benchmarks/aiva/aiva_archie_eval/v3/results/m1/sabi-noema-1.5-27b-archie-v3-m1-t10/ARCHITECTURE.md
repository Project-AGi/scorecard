# Architecture

Aidon is an autonomous AI agent that transforms a natural-language goal into a verified, human-approved outcome through a sandboxed pipeline. The system centres on a `GoalRunner` orchestration loop that sequences planning, execution, verification, approval, and learning, while a governor enforces budget caps and an approval gate keeps a human in control of every consequential action.

## Diagram

```mermaid
flowchart TD
    A["User Goal<br/>src/system/main.py"] --> B{"Mode?"}
    B -->|"Ask"| C["InterviewRunner<br/>src/agentic/interview.py"]
    C --> D["Spec . verify<br/>src/agentic/spec.py"]
    D --> E
    B -->|"Plan / Execute"| E["Research & Recall<br/>src/agentic/research.py<br/>src/memory/memory.py"]
    E --> F{"Saved DAG match?<br/>src/agentic/adapt.py"}
    F -->|"Yes"| G["adapt_dag / compose_dags<br/>src/agentic/dag.py"]
    F -->|"No"| H["PlanningMixin ._ plan<br/>src/agentic/planning.py"]
    G --> I["DAG . validate<br/>src/agentic/dag.py"]
    H --> I
    I --> J{"Valid?"}
    J -->|"No"| H
    J -->|"Yes"| K["Sandbox Execute<br/>src/capabilities/sandbox.py<br/>src/agentic/dag_executor.py<br/>src/capabilities/tools.py"]
    K --> L{"verify_plan<br/>src/agentic/verify.py"}
    L -->|"Fail"| M{"attempts < MAX?"}
    M -->|"Yes"| K
    M -->|"No"| N["Run Failed"]
    L -->|"Pass"| O["ApprovalGate . ask<br/>src/interface/approval.py"]
    O -->|"Reject / Timeout"| P["Fail Closed"]
    O -->|"Approve"| Q["Live Execution<br/>src/capabilities/execution.py"]
    Q --> R{"Live verify<br/>src/agentic/verify.py"}
    R -->|"Fail"| S["Rollback"]
    R -->|"Pass"| T["Learn & Persist<br/>src/agentic/dag_store.py<br/>src/agentic/learn_cycle.py<br/>src/capabilities/skill_lifecycle.py"]
    T --> U["Run Finalization<br/>src/agentic/run_finalization.py"]
```

## How it works

A goal enters through `src/system/main.py`, which constructs a `GoalRunner` (defined in `src/agentic/loop.py`) together with a `Sandbox`, an `ApprovalGate`, a `ModelClient`, and a `Memory` instance via the helpers in `src/system/runtime.py`. The user can select one of three modes: **Ask**, **Plan** (default), or **Execute**. In Ask mode the `InterviewRunner` in `src/agentic/interview.py` conducts a guided conversation to produce a `Spec` object; the spec is then validated by `Spec.verify` in `src/agentic/spec.py` before the flow continues. Plan and Execute modes skip the interview and proceed directly.

The next phase is research and recall. The `Researcher` in `src/agentic/research.py` fetches and extracts source-backed facts, while the `Memory` class in `src/memory/memory.py` queries past episodes, knowledge, and experience through its vector-store adapters (SQLite+FAISS or Qdrant, selected in `src/memory/stores.py`). If a previously saved DAG is similar enough, `adapt_dag` and `compose_dags` in `src/agentic/dag.py` (backed by helpers in `src/agentic/adapt.py`) recall and adapt it to the new goal, avoiding redundant planning. Otherwise `PlanningMixin._plan` in `src/agentic/planning.py` asks the agentic model to produce a fresh plan.

The result is a `DAG` of typed `DAGNode` objects with explicit dependencies, deliverables, and acceptance criteria. The DAG is validated (cycle check, referential integrity) and topologically ordered. Execution then runs inside the `Sandbox` in `src/capabilities/sandbox.py`, which isolates commands with resource limits and an optional network policy. Step-level work is dispatched through the `ToolRegistry` in `src/capabilities/tools.py` and coordinated by the `DAGExecutor` in `src/agentic/dag_executor.py`, which supports parallel workers and crash-resume checkpoints.

After each step (or the full plan) runs, `verify_plan` in `src/agentic/verify.py` checks the actual deliverables in the workdir against the stated criteria—examining file contents, ledger totals, and exact-text requirements—rather than trusting model assertions. If verification fails, the `PlanRunMixin` in `src/agentic/plan_run.py` repairs only the failed steps, up to `MAX_ATTEMPTS` (three) per step and `MAX_PLAN_REPAIRS` for the plan as a whole, looping back into the sandbox. If the attempt budget is exhausted the run is marked failed.

Once sandbox verification passes, control reaches the `ApprovalGate.ask` call in `src/interface/approval.py`. The gate presents a decision card to the human owner (via WebUI, WhatsApp, or Slack) and waits. It fails closed on timeout: if no response arrives within the configured window the action is denied. A rejection likewise stops the flow. Only an explicit approval unlocks live execution in `src/capabilities/execution.py`, where the approved steps are run for real. Live results are re-verified with the same `verify_plan` function; a failure triggers a rollback.

After a successful run, the system learns. `DagStore` in `src/agentic/dag_store.py` persists the final DAG under the Aidon home for future recall. The idle `run_learn_cycle` in `src/agentic/learn_cycle.py` consolidates the skill library, and `LifecycleStore` in `src/capabilities/skill_lifecycle.py` tracks candidate → validated → trusted transitions so that only trusted skills enter future plan prompts. The `Governor` in `src/agentic/governor.py` enforces per-conversation caps on model calls, tokens, and learns, failing closed when a cap is hit. Finally, `RunFinalizationMixin` in `src/agentic/run_finalization.py` closes out the run, writes the `RunReport`, and resolves the conversation.