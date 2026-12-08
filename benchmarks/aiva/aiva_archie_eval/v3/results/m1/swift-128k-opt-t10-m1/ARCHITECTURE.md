# Architecture

Aidon is organized as a local, config-driven agent runtime. `src/system/main.py` parses goals and starts a run. `src/system/runtime.py` builds shared dependencies from `src/system/config.py`, including memory, sandbox, approval gate, researcher, and governor. The core execution owner is `GoalRunner` in `src/agentic/loop.py`; it coordinates intake, planning, execution, verification, approval, and learning. Goals may be converted into a verified `Spec` through `InterviewRunner` and `Spec` when details are missing. `Researcher` gathers sourced facts, while `PlanningMixin` produces a plan/DAG using memory recall. `DAG` validates dependencies and `DAGExecutor` executes nodes, with `Sandbox` and `ToolRegistry` performing isolated work. `verify_plan` checks deliverables against criteria before any live action. `ApprovalGate` provides the human decision point and fails closed on timeout/no. After approval, `PlanRunMixin` runs the approved plan, verifies live results, repairs failures within bounded attempts, then persists learned DAGs in `DagStore` and memory through `Memory`.

## Diagram

```mermaid
flowchart TD
    A["User goal"] --> B["src/system/main.py"]
    B --> C["src/system/runtime.py"]
    C --> D["src/system/config.py"]
    C --> E["src/memory/memory.py"]
    C --> F["src/capabilities/sandbox.py"]
    C --> G["src/interface/approval.py"]
    B --> H["src/agentic/loop.py:GoalRunner"]
    H --> I{"Verified spec exists?"}
    I -- "No" --> J["src/agentic/interview.py:InterviewRunner"]
    J --> K["src/agentic/spec.py:Spec.verify"]
    K --> I
    I -- "Yes" --> L["src/agentic/research.py:Researcher.research"]
    L --> M["src/agentic/planning.py:PlanningMixin._plan"]
    M --> N["src/memory/memory.py:recall"]
    N --> M
    M --> O["src/agentic/dag.py:DAG.validate"]
    O --> P{"DAG valid?"}
    P -- "No" --> Q["src/agentic/planning.py:PlanningMixin._research_and_replan"]
    Q --> L
    P -- "Yes" --> R["src/agentic/dag_executor.py:DAGExecutor.execute"]
    R --> S["src/capabilities/sandbox.py:Sandbox.run"]
    S --> T["src/capabilities/tools.py:ToolRegistry.call"]
    T --> U["src/agentic/verify.py:verify_plan"]
    U --> V{"Sandbox verification passed?"}
    V -- "No, attempts remain" --> W["src/agentic/plan_run.py:PlanRunMixin repair"]
    W --> R
    V -- "Yes" --> X["src/interface/approval.py:ApprovalGate.ask"]
    X --> Y{"Human approved?"}
    Y -- "No or timeout" --> Z["Fail closed"]
    Y -- "Yes" --> AA["src/agentic/plan_run.py:PlanRunMixin._execute_plan"]
    AA --> AB["src/capabilities/sandbox.py:Sandbox.run"]
    AB --> AC["src/agentic/verify.py:verify_plan"]
    AC --> AD{"Live verification passed?"}
    AD -- "No, repairs remain" --> W
    AD -- "Yes" --> AE["src/agentic/dag_store.py:DagStore.learn"]
    AE --> AF["src/memory/memory.py:record"]
    AF --> AG["Completion"]
```

## How it works

Aidon starts from a user goal entering the system through `main.py`. The runtime layer prepares the environment and constructs the object graph needed by `GoalRunner`: configuration, memory, sandbox, approval gate, researcher, and related execution support. This separation lets CLI and service entry points share the same goal loop.

When a goal is processed, the agent first establishes a reliable specification. If the goal is under-specified, the interview path uses `InterviewRunner` to ask for missing details and `Spec` to verify the resulting sheet. Once a spec exists, research can run. `Researcher` provides sourced facts, and `PlanningMixin` combines those facts with recalled memory to build a structured plan. The plan is represented through `DAG`, which validates dependencies before execution.

Execution begins in the sandbox. `DAGExecutor` drives node execution, while `Sandbox` isolates commands and `ToolRegistry` exposes the tools the loop can call. Results are checked by `verify_plan`, which treats verification as evidence rather than model assertion. If sandbox verification fails, control returns to bounded repair/replanning. Only after sandbox verification succeeds does the flow reach `ApprovalGate`, where a human decides whether live action may proceed.

Approval is fail-closed: absent approval or timeout stops the live path. When approved, `PlanRunMixin` executes the approved plan, verifies live results, and returns to repair if needed. On success, learned workflows are saved through `DagStore` and recorded in memory so later similar goals can adapt prior experience instead of starting from scratch.