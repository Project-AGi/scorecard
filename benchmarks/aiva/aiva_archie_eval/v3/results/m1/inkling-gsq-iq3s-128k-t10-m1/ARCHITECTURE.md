# Architecture

## Diagram

```mermaid
flowchart TD
    A["User goal — CLI / WebUI / WhatsApp / Slack"] --> B["src/system/main.py — main()"]
    B --> C["src/agentic/loop.py — GoalRunner.run"]
    C --> D{"Mode?"}
    D -->|Ask| E["src/agentic/interview.py — InterviewRunner"]
    E --> F{"Spec verified?"}
    F -->|No| E
    F -->|Yes| G["src/agentic/research.py — Researcher"]
    D -->|Plan / Execute| G
    G --> H["src/agentic/planning.py — PlanningMixin._plan"]
    H --> MEM["src/memory/memory.py — Memory.recall"]
    MEM --> H
    H --> AD["src/agentic/adapt.py — adapt_experience"]
    AD --> H
    H --> I["src/agentic/dag.py — DAG (nodes, deps, deliverables, criteria)"]
    I --> J["src/agentic/dag_executor.py — DAGExecutor"]
    J --> K["src/capabilities/sandbox.py — Sandbox"]
    K --> L["src/capabilities/tools.py — ToolRegistry"]
    L --> J
    J --> M["src/agentic/verify.py — verify_plan"]
    M -->|criteria fail| N{"Repair attempts left? (max 3)"}
    N -->|Yes| J
    N -->|No| O["src/interface/approval.py — ApprovalGate.ask"]
    M -->|pass| O
    O -->|reject / timeout| Q["Fail closed — stop"]
    O -->|approve| P["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    P --> R["src/agentic/dag_store.py — DagStore.learn"]
    R --> S["Saved DAG + skills — recall and adapt for future goals"]
```

## How it works

Aidon's goal-execution architecture is organized around a single loop: a user hands in a goal in plain language (via the CLI, WebUI, or messaging surfaces), and `src/system/main.py` boots the runtime — loading configuration, memory, the sandbox, the approval gate, and the goal runner. The core is `GoalRunner` in `src/agentic/loop.py`, which composes several mixins: `PlanningMixin` (plan construction and research replanning), `PlanRunMixin` (plan-wide validation, repair, and execution), `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `CapabilityInterviewMixin`.

Before planning, the agent can interview the user (Ask mode). `InterviewRunner` in `src/agentic/interview.py` turns chat answers into a verified `Spec` (`src/agentic/spec.py`), which is checked by `Spec.verify()`; unverified specs loop back to the interview. A spec sheet attached to the goal can also be loaded directly. Research (`src/agentic/research.py`) gathers facts with sources rather than model assertions. Planning (`PlanningMixin._plan`) builds a directed acyclic graph of steps — nodes with dependencies, deliverables, and acceptance criteria — represented by `DAG`/`DAGNode` in `src/agentic/dag.py`. The planner draws on memory (`Memory.recall` in `src/memory/memory.py`, backed by SQLite+FAISS or Qdrant via `src/memory/stores.py`) and on past workflows: `adapt.py` adapts a saved experience to the new goal instead of replaying it blindly.

Execution runs through `DAGExecutor` (`src/agentic/dag_executor.py`), which checkpoints each node and can resume after a crash, driving the `Sandbox` (`src/capabilities/sandbox.py`) and `ToolRegistry` (`src/capabilities/tools.py`) — the only tools the loop executes directly. After execution, `verify.py` checks the deliverables against the criteria by code (`verify_plan`, `check_criterion`, plus budget/exact-content/shopping-item criteria). Failed steps are repaired, at most 3 attempts; if repair is exhausted, the flow proceeds to approval. Every consequential action passes through `ApprovalGate.ask` (`src/interface/approval.py`), which fails closed on timeout; rejection stops the run. On approval, the live actions execute and the run is finalized. Finally, the workflow is persisted: `DagStore.learn` (`src/agentic/dag_store.py`) saves the DAG so future similar goals can recall and adapt it, and skills follow a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), with only trusted skills entering plan prompts. Governors (`src/agentic/governor.py`) cap calls, tokens, and learns per conversation, and the idle learn cycle (`src/agentic/learn_cycle.py`) consolidates the skill library. Plugins follow the same discipline: drafted, sandbox-tested, scanned, and adopted only on human approval (`src/capabilities/plugins.py`). The result is a fail-closed, human-in-the-loop pipeline: research → plan (DAG) → sandbox execute → verify → repair → approve → live → learn.