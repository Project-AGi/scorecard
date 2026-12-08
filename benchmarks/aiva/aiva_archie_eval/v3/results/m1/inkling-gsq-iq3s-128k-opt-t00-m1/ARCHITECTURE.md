# Architecture

## Diagram

```mermaid
flowchart TD
    Goal["User goal (CLI / WebUI / WhatsApp / Slack)"] --> Mode{"Mode?"}
    Mode -->|Ask| Interview["InterviewRunner (agentic/interview.py)"]
    Interview --> Spec{"Verified spec?"}
    Spec -->|No| Interview
    Spec -->|Yes| Research
    Mode -->|Plan| Research
    Mode -->|Execute| Research
    Research["Researcher (agentic/research.py) + Memory recall (memory/memory.py)"] --> Plan["PlanningMixin (agentic/planning.py) → DAG (agentic/dag.py)"]
    Plan --> Validate{"DAG valid?"}
    Validate -->|No| Plan
    Validate -->|Yes| Sandbox["Sandbox (capabilities/sandbox.py) + ToolRegistry (capabilities/tools.py)"]
    Sandbox --> Verify{"verify_plan (agentic/verify.py)"}
    Verify -->|Fail, attempts < 3| Repair["Repair failed steps (MAX_ATTEMPTS = 3)"]
    Repair --> Sandbox
    Verify -->|Pass| Gate{"ApprovalGate (interface/approval.py)"}
    Gate -->|Reject / timeout| Stop["Stop / abort"]
    Gate -->|Approve| Live["Live execution (capabilities/live.py)"]
    Live --> VerifyLive{"Verify live?"}
    VerifyLive -->|Fail| Rollback["Rollback"]
    VerifyLive -->|Pass| Learn["Learn: DagStore (agentic/dag_store.py) + skill lifecycle (capabilities/skill_lifecycle.py)"]
    Learn --> End["Done"]
```

## How it works

Aidon is an autonomous agent that takes a plain-language goal and drives it to completion. The entry point is `src/system/main.py` (`main(argv)`), which builds the runtime via `src/system/runtime.py`: a `Config` (`src/system/config.py`), a `Sandbox` (`src/capabilities/sandbox.py`), an `ApprovalGate` (`src/interface/approval.py`), a `_LazyMemory` (`src/memory/memory.py`), a governor (`src/agentic/governor.py`), and a researcher. The goal then enters `GoalRunner` (`src/agentic/loop.py`), whose `run(goal, spec, research_report, live_actions)` is the core loop.

The flow branches on mode. In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) interviews the user and produces a verified `Spec` (`src/agentic/spec.py`); the interview loops until the spec verifies. In Plan mode (the default) or Execute mode, the goal goes straight to research. Research (`src/agentic/research.py`) fetches facts with sources, and memory recall (`src/memory/memory.py`, backed by SQLite+FAISS or Qdrant via `src/memory/stores.py`) supplies past episodes and knowledge. `PlanningMixin` (`src/agentic/planning.py`) then constructs a plan as a DAG (`src/agentic/dag.py`) — nodes with dependencies, deliverables, and acceptance criteria — and validates it (`DAG.validate`). If validation fails, planning re-runs.

Execution happens in the sandbox: `Sandbox.run` (`src/capabilities/sandbox.py`) runs commands in an isolated workdir, and `ToolRegistry` (`src/capabilities/tools.py`) dispatches the tools the loop executes directly. `PlanRunMixin` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution; `DAGExecutor` (`src/agentic/dag_executor.py`) runs the DAG with crash-resume checkpoints. After execution, `verify_plan` (`src/agentic/verify.py`) checks deliverables and criteria by code — not by assertion. Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`); only failed steps are repaired.

Before any live action, the `ApprovalGate` (`src/interface/approval.py`) presents a decision card; it fails closed on timeout. On approval, live execution (`src/capabilities/live.py`) runs only what was approved, then verifies and rolls back on failure. On success, the run is learned: the DAG is persisted via `DagStore` (`src/agentic/dag_store.py`), skills follow a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), and the governor (`src/agentic/governor.py`) caps calls, tokens, and learns per conversation. Eligible successful workflows can be recalled and adapted to similar goals via `src/agentic/adapt.py` (`adapt_experience`), reducing repeated planning work.

The architecture is deliberately fail-closed: nothing unproven goes live, work runs in a sandbox first, verification is by code, and human approval gates every consequential action. Memory is hybrid (dense + sparse) with retention ranking, and the DAG is the unit of reuse — not a loose list of steps.