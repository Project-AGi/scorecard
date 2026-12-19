# Architecture

## Diagram

```mermaid
flowchart TD
    A["User goal"] --> B["Entry point: src/system/main.py"]
    B --> C["Runtime setup: src/system/runtime.py"]
    C --> D["GoalRunner: src/agentic/loop.py"]
    D --> E{"Mode: Ask interview?"}
    E -->|Yes| F["InterviewRunner: src/agentic/interview.py"]
    F --> G["Spec: src/agentic/spec.py"]
    G --> H{"Spec verified?"}
    H -->|No| F
    H -->|Yes| I["PlanningMixin: src/agentic/planning.py"]
    E -->|No| I
    I --> J["Memory recall: src/memory/memory.py"]
    J --> K["Researcher: src/agentic/research.py"]
    K --> L["Plan and DAG: src/agentic/dag.py"]
    L --> M{"Plan verified by verify_plan?"}
    M -->|No| N["Replan / repair plan"]
    N --> L
    M -->|Yes| O["PlanRunMixin._execute_plan: src/agentic/plan_run.py"]
    O --> P["Sandbox: src/capabilities/sandbox.py"]
    P --> Q["ToolRegistry: src/capabilities/tools.py"]
    Q --> R{"Step verified?"}
    R -->|No| S{"Attempts remaining?"}
    S -->|Yes| P
    S -->|No| T["Report failure"]
    R -->|Yes| U["ApprovalGate.ask: src/interface/approval.py"]
    U --> V{"Human approval?"}
    V -->|No| T
    V -->|Yes| W["Execute approved live actions"]
    W --> X["Verify results: src/agentic/verify.py"]
    X --> Y["Learn: DagStore and Memory"]
    Y --> Z["Completion"]
```

## How it works

Aidon executes a user goal through a staged, human-gated pipeline rather than a single autonomous pass. The entry point in `src/system/main.py` builds the runtime through `src/system/runtime.py`, which constructs the model client, sandbox, memory, governor, and approval gate before handing control to `GoalRunner` in `src/agentic/loop.py`. This separation keeps configuration and construction distinct from the goal loop itself.

When Ask mode is selected, `InterviewRunner` in `src/agentic/interview.py` interviews the user and produces a `Spec` in `src/agentic/spec.py`. The spec is verified before planning proceeds, so missing or ambiguous requirements are resolved in conversation rather than guessed during execution. Plan mode proceeds directly to planning, using the same downstream stages.

Planning is performed by `PlanningMixin` in `src/agentic/planning.py`. It recalls prior episodes and knowledge through `Memory` in `src/memory/memory.py`, gathers sourced facts with `Researcher` in `src/agentic/research.py`, and builds a plan represented as a DAG in `src/agentic/dag.py`. The DAG makes dependencies, deliverables, and acceptance criteria explicit. `verify_plan` in `src/agentic/verify.py` checks the plan against evidence before execution, and failed plans are replanned.

Execution is coordinated by `PlanRunMixin._execute_plan` in `src/agentic/plan_run.py`. Steps run inside `Sandbox` in `src/capabilities/sandbox.py`, using `ToolRegistry` in `src/capabilities/tools.py` for confined tool calls. Each step is verified, and only failed steps are repaired, with a bounded number of attempts, so the loop can cycle locally without restarting the whole goal. The `Governor` in `src/agentic/governor.py` enforces call, token, and learning caps, failing closed when limits are exceeded.

Before any live action, `ApprovalGate` in `src/interface/approval.py` asks the human for a decision, failing closed on timeout. Only approved actions proceed to live execution and final verification. On success, the workflow is learned through `DagStore` in `src/agentic/dag_store.py` and `Memory`, allowing similar future goals to recall and adapt prior DAGs instead of planning from scratch.