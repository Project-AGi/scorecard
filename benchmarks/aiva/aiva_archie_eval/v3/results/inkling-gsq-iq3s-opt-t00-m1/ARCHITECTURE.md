# Architecture

## Diagram

```mermaid
flowchart TD
    User([User goal]) --> Entry["src/system/main.py — main()"]
    Entry --> Mode{"Mode?"}
    Mode -->|Ask| Interview["InterviewRunner — agentic/interview.py"]
    Interview --> Spec["Spec — agentic/spec.py"]
    Mode -->|Plan| Plan
    Mode -->|Execute| Plan
    Spec --> Plan
    Plan["PlanningMixin — agentic/planning.py"] --> Memory["Memory — memory/memory.py"]
    Memory --> Plan
    Plan --> DAG["DAG — agentic/dag.py"]
    DAG --> Executor["DAGExecutor — agentic/dag_executor.py"]
    Executor --> Sandbox["Sandbox — capabilities/sandbox.py"]
    Sandbox --> Tools["ToolRegistry — capabilities/tools.py"]
    Tools --> Executor
    Executor --> Verify["verify_plan — agentic/verify.py"]
    Verify -->|fail| Repair{"Repair?"}
    Repair -->|attempts ≤ 3| Executor
    Repair -->|exhausted| Gate
    Verify -->|pass| Gate["ApprovalGate — interface/approval.py"]
    Gate -->|approved| Live["Live execution — capabilities/execution.py"]
    Gate -->|rejected / timeout| Stop([Stop — fail closed])
    Live --> Learn["Learn — dag_store.py, learn_cycle.py, adapt.py"]
    Learn --> Done([Done])
```

## How it works

Aidon is an autonomous agent that takes a single natural-language goal and drives it to completion. The entry point is `src/system/main.py` (`main(argv)`), which parses the command line (`cli_parser`), builds the runtime (`runtime.py`: `_make_memory`, `_make_governor`, `_make_web_researcher`, `_run_sandbox`, `_run_workspace`, `_cli_gate`, `_scheduled_gate`, `_LazyMemory`), and hands off to the goal loop in `agentic/loop.py` (`GoalRunner`). `GoalRunner` is composed from mixins: `PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `CapabilityInterviewMixin`.

The flow starts with mode selection. Plan mode is the default; Ask mode runs a guided interview (`InterviewRunner` in `agentic/interview.py`) that turns chat answers into a verified `Spec` (`agentic/spec.py`), which can also be loaded from an attached spec sheet. Execute mode runs straight through. Planning (`PlanningMixin._plan`) builds a plan — steps, deliverables, and acceptance criteria — represented as a directed acyclic graph (`DAG` in `agentic/dag.py`), not a loose list. Memory (`memory/memory.py`, backed by SQLite+FAISS or Qdrant via `stores.py`) supplies hybrid recall over past episodes and knowledge, and research (`Researcher` in `agentic/research.py`) gathers facts with sources.

Execution runs in a sandbox (`Sandbox` in `capabilities/sandbox.py`, with `ToolRegistry` in `capabilities/tools.py` as the only tools the loop executes directly). After execution, `verify_plan` (`agentic/verify.py`) checks deliverables against criteria by code, not assertion. Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`); plan-level repairs are bounded by `MAX_PLAN_REPAIRS`. Only after verification does the work pass through the `ApprovalGate` (`interface/approval.py`) — one decision card before any live action, fail-closed on timeout, with approvals also possible via WhatsApp/Slack replies. Approved work executes live, is verified, and rolls back on failure. Finally, the run is learned: the DAG is persisted (`dag_store.py`), skills follow a candidate → validated → trusted lifecycle (`skill_lifecycle.py`), and eligible successful workflows are saved and can be recalled and adapted to similar goals (`adapt.py`), reducing repeated planning work over time. The governor (`agentic/governor.py`) enforces file-based caps on calls, tokens, and learns, failing closed.