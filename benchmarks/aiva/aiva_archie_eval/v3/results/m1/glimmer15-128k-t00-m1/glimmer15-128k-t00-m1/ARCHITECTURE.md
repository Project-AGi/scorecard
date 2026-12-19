# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal - natural language"] --> Main["src/system/main.py - main"]
    Main --> ModeDecision{"Mode: Plan, Ask, or Execute?"}
    ModeDecision -->|Ask| Interview["src/agentic/interview.py - InterviewRunner"]
    ModeDecision -->|Plan or Execute| GoalRunner["src/agentic/loop.py - GoalRunner.run"]
    Interview --> SpecCheck{"Spec verified?"}
    SpecCheck -->|No| Interview
    SpecCheck -->|Yes| Spec["src/agentic/spec.py - Spec"]
    Spec --> GoalRunner
    GoalRunner --> MemoryRecall["src/memory/memory.py - Memory.recall"]
    MemoryRecall --> Research["src/agentic/research.py - Researcher"]
    Research --> Planner["src/agentic/planning.py - PlanningMixin._plan"]
    Planner --> DAG["src/agentic/dag.py - DAG"]
    DAG --> PlanRun["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    PlanRun --> SandboxTools["src/capabilities/sandbox.py - Sandbox and src/capabilities/tools.py - ToolRegistry"]
    SandboxTools --> Verify["src/agentic/verify.py - verify_plan"]
    Verify --> StepDecision{"Verification passed?"}
    StepDecision -->|No, attempts remain| Repair["Repair failed steps only"]
    Repair --> PlanRun
    StepDecision -->|No, attempts exhausted| GoalRunner
    StepDecision -->|Yes| Approval["src/interface/approval.py - ApprovalGate.ask"]
    Approval --> ApprovalDecision{"Human approved?"}
    ApprovalDecision -->|No| GoalRunner
    ApprovalDecision -->|Yes| LiveExec["Live execution of approved actions"]
    LiveExec --> LiveVerify{"Live verification passed?"}
    LiveVerify -->|No| Rollback["Rollback on failure"]
    Rollback --> GoalRunner
    LiveVerify -->|Yes| Learn["src/agentic/dag_store.py - DagStore and src/memory/memory.py - Memory"]
    Learn --> Complete["Goal complete"]
    DAG -.->|adapted from saved workflow| Adapt["src/agentic/adapt.py - adapt_experience"]
    Adapt -.-> Planner
```

## How it works

Aidon starts at `src/system/main.py`, which builds the runtime through `src/system/runtime.py` and hands a goal to `GoalRunner` in `src/agentic/loop.py`. Plan mode is the default path. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user until a `Spec` in `src/agentic/spec.py` can be verified; only then does execution proceed. This keeps underspecified goals from becoming unverified plans.

Once inside `GoalRunner`, the flow first recalls relevant episodes and knowledge from `Memory` in `src/memory/memory.py`, then gathers sourced evidence with `Researcher` in `src/agentic/research.py`. Planning then happens in `PlanningMixin` in `src/agentic/planning.py`, producing a `DAG` in `src/agentic/dag.py` rather than a loose list: nodes carry dependencies, deliverables, and acceptance criteria, and saved workflows can be adapted through `adapt_experience` in `src/agentic/adapt.py`.

Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py`. Work runs inside `Sandbox` in `src/capabilities/sandbox.py` using tools from `ToolRegistry` in `src/capabilities/tools.py`, so unproven steps do not touch live state. Results are checked by `verify_plan` in `src/agentic/verify.py`; failed steps are repaired and retried, with the loop returning to planning when attempts are exhausted. Only after sandbox verification does `ApprovalGate` in `src/interface/approval.py` present a single human decision before any live action. Approved actions execute live, are verified again, and roll back on failure. Successful runs are persisted through `DagStore` in `src/agentic/dag_store.py` and `Memory`, so later similar goals can recall and adapt prior workflows instead of planning from scratch.