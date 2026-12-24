# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal in natural language"] --> M["src/system/main.py"]
    M --> R["src/system/runtime.py"]
    R --> G["GoalRunner — src/agentic/loop.py"]
    G --> Mode{"Mode: Plan, Ask, or Execute?"}

    Mode -->|Ask| I["InterviewRunner — src/agentic/interview.py"]
    Mode -->|Plan or Execute| P["PlanningMixin._plan — src/agentic/planning.py"]
    I --> S["Spec — src/agentic/spec.py"]
    S --> SpecOK{"Spec verified?"}
    SpecOK -->|No| I
    SpecOK -->|Yes| P

    P --> Mem["Memory.recall — src/memory/memory.py"]
    P --> Res["Researcher.research — src/agentic/research.py"]
    Mem --> Adapt["adapt_experience — src/agentic/adapt.py"]
    Adapt --> DAG["DAG — src/agentic/dag.py"]
    Res --> DAG
    P --> DAG

    DAG --> Exec["DAGExecutor.execute — src/agentic/dag_executor.py"]
    Exec --> PR["PlanRunMixin._execute_plan — src/agentic/plan_run.py"]
    PR --> SB["Sandbox.run — src/capabilities/sandbox.py"]
    SB --> Tools["ToolRegistry.call — src/capabilities/tools.py"]
    Tools --> V["verify_plan — src/agentic/verify.py"]
    V --> StepOK{"Step verified?"}
    StepOK -->|Yes| Gate["ApprovalGate.ask — src/interface/approval.py"]
    StepOK -->|No| Attempts{"Attempts < 3?"}
    Attempts -->|Yes| PR
    Attempts -->|No| Gate

    Gate --> Approved{"Approved?"}
    Approved -->|No| Done["Completion"]
    Approved -->|Yes| Live["Live execution of approved actions only"]
    Live --> LiveOK{"Live verified?"}
    LiveOK -->|No| Rollback["Rollback on failure"]
    Rollback --> Done
    LiveOK -->|Yes| Learn["DagStore.learn and Memory.record — src/agentic/dag_store.py and src/memory/memory.py"]
    Learn --> Done
```

## How it works

Aidon starts through `src/system/main.py`, which uses `src/system/runtime.py` to construct the configured model client, sandbox, approval gate, memory, governor, and research helpers from `src/system/config.py`. The resulting `GoalRunner` in `src/agentic/loop.py` drives the run.

Plan mode is the default. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user and produces a `Spec` in `src/agentic/spec.py`; the spec must verify before planning proceeds. Planning then recalls prior episodes and knowledge through `src/memory/memory.py`, gathers sourced facts through `Researcher` in `src/agentic/research.py`, and builds a DAG of steps, deliverables, and acceptance criteria. Saved workflows can be adapted with `adapt_experience` in `src/agentic/adapt.py` instead of being replayed unchanged.

Execution runs in a `Sandbox` from `src/capabilities/sandbox.py`, using tools from `ToolRegistry` in `src/capabilities/tools.py`. `verify_plan` in `src/agentic/verify.py` checks deliverables against criteria by evidence rather than assertion. Failed steps are repaired, with at most three attempts, before the run reaches `ApprovalGate` in `src/interface/approval.py`. Only approved actions go live; live work is verified again, with rollback on failure. Successful runs are then persisted through `DagStore` and `Memory`, so later similar goals can recall and adapt the workflow.