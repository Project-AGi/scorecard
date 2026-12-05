# Architecture

## Diagram

```mermaid
flowchart TD
    A["main (system/main.py)"] --> B["GoalRunner.run (agentic/loop.py)"]
    B --> C{"Mode?"}
    C -- "Ask" --> D["InterviewRunner.start_from_message (agentic/interview.py)"]
    D --> E["Spec (agentic/spec.py)"]
    C -- "attached spec sheet" --> F["Spec.parse_spec_sheet (agentic/spec.py)"]
    C -- "Plan / Execute" --> G["PlanningMixin._plan (agentic/planning.py)"]
    E --> G
    F --> G
    G --> H["DAG (agentic/dag.py)"]
    H --> I["DAGExecutor.execute (agentic/dag_executor.py)"]
    I --> J["Sandbox.run (capabilities/sandbox.py)"]
    I --> K["ToolRegistry.call (capabilities/tools.py)"]
    I --> L["PluginRegistry.call (capabilities/plugins.py)"]
    I --> M["verify_plan (agentic/verify.py)"]
    M --> N{"Verified?"}
    N -- "no, attempt < MAX_ATTEMPTS" --> I
    N -- "yes" --> O["ApprovalGate.ask (interface/approval.py)"]
    O --> P{"Approved?"}
    P -- "no / timeout" --> Q["RunFinalizationMixin (agentic/loop.py)"]
    P -- "yes" --> R["PlanExecutionMixin (agentic/loop.py)"]
    R --> Q
    Q --> S["DagStore.learn (agentic/dag_store.py)"]
    Q --> T["run_learn_cycle (agentic/learn_cycle.py)"]
```

## How it works

Aidon runs a single goal through a fixed pipeline that trades raw autonomy for verifiability. The entry point is `main` in `system/main.py`, which assembles the runtime and hands control to `GoalRunner.run` in `agentic/loop.py`. That runner is the orchestrator: it is composed of mixins (`PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, `CapabilityInterviewMixin`) and it talks to the model through `ModelClient`, to isolation through `Sandbox`, to tools through `ToolRegistry`, and to the human through `ApprovalGate`.

The first branch is mode selection. In Ask mode, `InterviewRunner` in `agentic/interview.py` conducts a chat interview that produces a verified `Spec`; an attached spec sheet is parsed directly by `Spec.parse_spec_sheet`; Plan and Execute modes proceed straight to planning. All paths converge on `PlanningMixin._plan`, which builds the workflow as a `DAG` in `agentic/dag.py` — a graph of steps with dependencies, deliverables, and acceptance criteria rather than a loose list.

Execution runs inside `DAGExecutor`, which drives `Sandbox.run` for isolated commands and dispatches tool calls through `ToolRegistry` and `PluginRegistry`. Every step is checked by `verify_plan` in `agentic/verify.py`, which asserts evidence in the workdir rather than trusting model output. Failed steps are repaired in a loop bounded by `MAX_ATTEMPTS`, so only broken steps are retried. Before anything goes live, `ApprovalGate.ask` presents one decision card that fails closed on timeout. Approved actions are carried out by `PlanExecutionMixin`, and the run is finished by `RunFinalizationMixin`, which persists the DAG via `DagStore.learn` and runs the idle `run_learn_cycle` so future similar goals can recall and adapt past workflows.