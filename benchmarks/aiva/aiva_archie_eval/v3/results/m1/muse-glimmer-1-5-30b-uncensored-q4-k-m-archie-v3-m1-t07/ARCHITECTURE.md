# Architecture

## Diagram

```mermaid
flowchart TD
    A["User goal"] --> B["src/system/main.py main()"]
    B --> C["src/agentic/loop.py GoalRunner.run()"]
    C --> D{"Mode: Ask, Plan, or Execute?"}
    D -->|Ask| E["src/agentic/interview.py InterviewRunner"]
    E --> F["src/agentic/spec.py Spec.verify()"]
    F --> G{"Spec verified?"}
    G -->|No| E
    G -->|Yes| H
    D -->|Plan or Execute| H["src/agentic/planning.py PlanningMixin._plan()"]
    H --> I["src/memory/memory.py Memory.recall()"]
    H --> J["src/agentic/research.py Researcher.research()"]
    I --> K["src/agentic/dag.py DAG"]
    J --> K
    K --> L["src/agentic/plan_run.py PlanRunMixin._execute_plan()"]
    L --> M["src/capabilities/sandbox.py Sandbox.run()"]
    L --> N["src/capabilities/tools.py ToolRegistry.call()"]
    M --> O["src/agentic/verify.py verify_plan()"]
    N --> O
    O --> P{"Verified?"}
    P -->|No, attempts remain| Q["Repair failed step, max 3 attempts"]
    Q --> L
    P -->|Yes| R["src/interface/approval.py ApprovalGate.ask()"]
    R --> S{"Approved?"}
    S -->|No| Z["Completion: not approved"]
    S -->|Yes| T["Live execution via PlanRunMixin._execute_plan()"]
    T --> U["src/agentic/verify.py verify_plan()"]
    U --> V{"Live verified?"}
    V -->|No| W["Rollback or repair"]
    W --> L
    V -->|Yes| X["src/agentic/dag_store.py DagStore.learn()"]
    X --> Y["src/memory/memory.py Memory.record()"]
    X --> AA["src/agentic/adapt.py adapt_experience()"]
    AA --> I
    Y --> Z2["Completion"]
    Z --> Z2
```

## How it works

Aidon starts from a single user goal expressed in natural language. The entry point, `src/system/main.py`, constructs the runtime through helpers in `src/system/runtime.py` and hands the goal to `GoalRunner.run()` in `src/agentic/loop.py`. That runner coordinates the whole lifecycle: planning, sandboxed execution, verification, human approval, live execution, and learning.

Before planning, Aidon may clarify the goal. Plan mode is the default, Ask mode uses `InterviewRunner` in `src/agentic/interview.py` to interview the user and produce a `Spec` in `src/agentic/spec.py`. If the spec is not verified, the interview continues. Once a usable goal or spec exists, `PlanningMixin._plan()` in `src/agentic/planning.py` builds a plan as a DAG using `src/agentic/dag.py`, drawing on prior work recalled through `Memory.recall()` in `src/memory/memory.py` and, where needed, sourced facts from `Researcher.research()` in `src/agentic/research.py`.

Execution is deliberately separated from live action. `PlanRunMixin._execute_plan()` in `src/agentic/plan_run.py` runs steps through the isolated `Sandbox` in `src/capabilities/sandbox.py` and the confined `ToolRegistry` in `src/capabilities/tools.py`. Results are checked by `verify_plan()` in `src/agentic/verify.py`, which inspects deliverables against acceptance criteria rather than trusting assertions. Failed steps are repaired and retried, at most three attempts, before the run proceeds.

Only after sandboxed verification does Aidon ask the human. `ApprovalGate.ask()` in `src/interface/approval.py` presents a decision before any live action, failing closed when unapproved. Approved work then executes live, is verified again, and can be rolled back or repaired on failure. Successful runs are learned through `DagStore.learn()` in `src/agentic/dag_store.py` and `Memory.record()`, so a later similar goal can recall and adapt the saved workflow through `adapt_experience()` in `src/agentic/adapt.py` instead of planning from scratch.