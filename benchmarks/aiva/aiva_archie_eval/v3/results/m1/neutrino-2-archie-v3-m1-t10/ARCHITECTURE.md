# Architecture

# Diagram

```mermaid
flowchart TD
    USER["User goal (CLI / WebUI / messaging)"] --> MODE{"Choose mode"}
    MODE -->|Plan — default| RESEARCH["Research and recall (research.py, memory.py)"]
    MODE -->|Ask| INTERVIEW["InterviewRunner (interview.py)"]
    INTERVIEW --> SPEC["Spec (spec.py), verified"]
    SPEC --> RESEARCH
    RESEARCH --> PLAN["PlanningMixin._plan / _research_and_replan (planning.py)"]
    PLAN --> DAG["DAG (dag.py): steps, dependencies, deliverables, criteria"]
    DAG --> EXEC["PlanRunMixin._execute_plan (plan_run.py)"]
    EXEC --> DAGEXEC["DAGExecutor (dag_executor.py)"]
    DAGEXEC --> TOOLS["ToolRegistry.call (tools.py) via Sandbox (sandbox.py)"]
    TOOLS --> EXEC
    DAGEXEC -->|transient crash / resume| DAGEXEC
    EXEC --> VERIFY["verify.verify_plan (verify.py)"]
    VERIFY -->|fail — repair, use only failed steps| PLAN
    VERIFY -->|pass| GATE{"ApprovalGate.ask — fail-closed on timeout"}
    GATE -->|approve| LIVE["Live action (loop.py)"]
    GATE -->|reject / timeout| STOP["Stopped — nothing unproven goes live"]
    LIVE --> LEARN["Learn — persist DAG/skills (dag_store.py, learn_cycle.py)"]
    LEARN --> USER
```

# How it works

Aidon's goal-execution architecture is layered around a single loop in `src/agentic/loop.py` (`GoalRunner`), orchestrating the rest of `src/agentic/`, `src/memory/`, `src/capabilities/`, and `src/interface/`. Intake starts at the command line (`src/system/main.py`), the WebUI, or messaging, which deliver the user's goal in plain language. The default mode is Plan; Ask mode instead routes the goal through `InterviewRunner` (`src/agentic/interview.py`), which turns the conversation into a verified `Spec` (`src/agentic/spec.py`), or the user attaches a spec sheet to provide requirements up front. Execute mode runs straight through.

Research and recall come next: `Researcher` (`src/agentic/research.py`) fetches facts with sources rather than model assertions, and `Memory` (`src/memory/memory.py`) supplies hybrid recall over past episodes and knowledge through the configured store (SQLite+FAISS, Qdrant, or in-memory fallback, per `src/memory/stores.py`). This feeds planning.

Planning happens in `PlanningMixin` (`src/agentic/planning.py`): the agent builds a goal-specific plan as a directed acyclic graph (`src/agentic/dag.py`) with steps, deliverables, and acceptance criteria, not a loose list. Adaptation (`src/agentic/adapt.py`) reuses saved workflows for similar goals rather than replaying blindly, and `DagStore` (`src/agentic/dag_store.py`) persists successful DAGs so later goals can be recalled and adapted.

Execution runs through `PlanRunMixin` (`src/agentic/plan_run.py`), which drives the DAG via `DAGExecutor` (`src/agentic/dag_executor.py`), including crash checkpoints and resume on transient failures, with parallel workers bounded by `resolve_parallel_workers`. Tools are called only in the sandbox (`Sandbox` in `src/capabilities/sandbox.py`, `ToolRegistry` in `src/capabilities/tools.py`), with plugins adopted only after sandbox testing and human approval (`src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`).

Verification is code-based, not model-asserted: `verify_plan` (`src/agentic/verify.py`) checks deliverables and criteria, including currency and exact-content criteria, against the ledger. Failures route back to planning; only failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`). Before any live action, `ApprovalGate` (`src/interface/approval.py`) asks one decision card per high-impact action; it fails closed on timeout, and rejections also stop execution. Approved work then goes live with verification and rollback on failure.

After execution, Aidon learns: the DAG is persisted (`dag_store.learn`), skills follow a candidate → validated → trusted lifecycle, and the idle learn cycle (`src/agentic/learn_cycle.py`) sweeps the skill library within governor caps (`Governor` in `src/agentic/governor.py`). Lightweight phases can use faster model tiers, and `RAG`, `clear`... the plan, DAG, ledger, and deliverables are meant to agree by code before approval — though deterministic plan validation is still future work, not built. Autonomy is bounded throughout: execution runs in the sandbox first, verification is code-based, and only proven work goes live, which is the defining trust boundary of this architecture.