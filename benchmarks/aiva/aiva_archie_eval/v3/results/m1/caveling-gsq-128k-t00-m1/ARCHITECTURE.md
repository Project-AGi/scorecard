# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal (chat / WhatsApp / Slack / CLI)"] --> Main["src/system/main.py — entry point"]
    Main --> Mode{"Mode?"}
    Mode -->|Ask| Interview["src/agentic/interview.py — InterviewRunner"]
    Mode -->|Plan| Plan
    Mode -->|Execute| Plan
    Interview --> Spec["src/agentic/spec.py — Spec / spec sheet"]
    Spec --> Plan["src/agentic/planning.py — PlanningMixin / _plan"]
    Plan --> DAG["src/agentic/dag.py — DAG / DAGNode"]
    DAG --> Executor["src/agentic/dag_executor.py — DAGExecutor"]
    Executor --> Sandbox["src/capabilities/sandbox.py — Sandbox"]
    Executor --> Tools["src/capabilities/tools.py — ToolRegistry"]
    Executor --> Verify["src/agentic/verify.py — verify_plan"]
    Verify -->|fail, attempts left| Repair["src/agentic/plan_run.py — PlanRunMixin repair (max 3)"]
    Repair --> Executor
    Verify -->|pass| Gate["src/interface/approval.py — ApprovalGate"]
    Gate -->|approved| Live["Live execution — src/capabilities/execution.py / live.py"]
    Gate -->|timeout / reject| Stop["Stop / fail closed"]
    Live --> Learn["src/agentic/learn_cycle.py — run_learn_cycle"]
    Live --> Store["src/agentic/dag_store.py — DagStore.learn"]
    Learn --> Memory["src/memory/memory.py — Memory"]
    Store --> Memory
    Plan --> Research["src/agentic/research.py — Researcher"]
    Research --> Plan
    Plan --> Memory
    Main --> Governor["src/agentic/governor.py — Governor"]
```

## How it works

Aidon is an autonomous goal-execution agent. A user supplies a goal in plain language through the CLI, WebUI, WhatsApp, or Slack; `src/system/main.py` is the entry point and wires up a `GoalRunner` (`src/agentic/loop.py`) with a model client, sandbox, approval gate, memory, and tools. The runner composes several mixins — planning, plan execution, plan run, tool dispatch, run finalization, run support, and capability interview — rather than a single monolithic loop.

The flow starts with mode selection. Plan mode is the default; Ask mode runs an interview (`src/agentic/interview.py`) that turns chat answers into a verified spec (`src/agentic/spec.py`, with a spec sheet). An attached spec sheet can also be loaded directly, or Execute mode can run straight through. Research (`src/agentic/research.py`) gathers facts with sources, and hybrid recall over past episodes and knowledge (`src/memory/memory.py`, backed by SQLite+FAISS or Qdrant via `src/memory/stores.py`) informs planning.

Planning (`src/agentic/planning.py`) produces a DAG of steps (`src/agentic/dag.py`) with dependencies, deliverables, and acceptance criteria — not a loose list. The DAG executor (`src/agentic/dag_executor.py`) runs nodes, with crash-resume checkpoints, in a sandbox (`src/capabilities/sandbox.py`) via sandbox tools (`src/capabilities/tools.py`). Verification (`src/agentic/verify.py`) checks deliverables and criteria by code; failed steps are repaired at most 3 attempts (`src/agentic/plan_run.py`). Only after verification does the approval gate (`src/interface/approval.py`) decide — fail-closed on timeout — before live execution.

After a successful run, the DAG is persisted (`src/agentic/dag_store.py`) and skills are learned (`src/agentic/learn_cycle.py`), so the next similar goal can recall and adapt the workflow (`src/agentic/adapt.py`). A governor (`src/agentic/governor.py`) caps calls, tokens, and learns per conversation. Memory records episodic and knowledge points, with retention and pruning, and the whole loop is bounded by budgets and trace.

Note: the snapshot provides signatures, not bodies, so this describes the architecture at the level the snapshot supports; exact internal call order within each mixin is not fully specified.