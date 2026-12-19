# Architecture

## Diagram

```mermaid
flowchart TD
    A["User goal: chat, CLI, WhatsApp, or Slack"]
    B["src/system/main.py - main()"]
    C["src/system/runtime.py - runtime construction"]
    D["src/agentic/loop.py - GoalRunner.run()"]
    MC["src/system/model_client.py - ModelClient.chat_response()"]
    GOV["src/agentic/governor.py - Governor.check()"]
    E{"Ask mode interview?"}
    F["src/agentic/interview.py - InterviewRunner"]
    G["src/agentic/spec.py - Spec.verify()"]
    H{"Spec verified?"}
    I["src/agentic/research.py - Researcher.research()"]
    J["src/memory/memory.py - Memory.recall()"]
    K["src/agentic/planning.py - PlanningMixin._plan()"]
    L["src/agentic/dag.py - DAG and adapt_dag()"]
    M["src/agentic/dag_executor.py - DAGExecutor.execute()"]
    N["src/capabilities/tools.py - ToolRegistry.call()"]
    O["src/capabilities/sandbox.py - Sandbox.run()"]
    P["src/agentic/verify.py - verify_plan()"]
    Q{"All steps verified?"}
    R["Repair failed step only - max 3 attempts"]
    S["src/interface/approval.py - ApprovalGate.ask()"]
    T{"Human approves before live action?"}
    U["src/agentic/plan_run.py - PlanRunMixin._execute_plan()"]
    V["src/agentic/dag_store.py - DagStore.learn()"]
    W["src/memory/memory.py - Memory.record()"]
    X["Completion - RunReport"]

    A --> B
    B --> C
    C --> D
    D --> GOV
    GOV --> E
    D --> MC
    MC --> K
    E -- Yes --> F
    E -- No --> I
    F --> G
    G --> H
    H -- No --> F
    H -- Yes --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q
    Q -- No --> R
    R --> M
    Q -- Yes --> S
    S --> T
    T -- No or timeout --> K
    T -- Yes --> U
    U --> V
    U --> W
    V --> X
    W --> X
```

## How it works

Aidon starts from a natural-language goal supplied through the command line, WebUI, chat, WhatsApp, or Slack. `src/system/main.py` is the entry point, and `src/system/runtime.py` builds the runtime around it: a model client, sandbox, approval gate, memory, governor, and researcher. That construction is handed to `GoalRunner` in `src/agentic/loop.py`, whose `run()` method coordinates the whole goal lifecycle rather than leaving each stage independent.

When Ask mode is used, `InterviewRunner` in `src/agentic/interview.py` turns conversation into a `Spec` in `src/agentic/spec.py`. The spec is verified before planning proceeds; if verification fails, the flow returns to the interview. In Plan or Execute mode, the goal proceeds more directly. Either way, research and recall come next: `Researcher` gathers sourced facts, and `Memory.recall()` retrieves relevant past episodes and knowledge. Planning then uses the model client through `PlanningMixin._plan()` to produce steps with deliverables and acceptance criteria, represented as a DAG in `src/agentic/dag.py`. Saved workflows can be adapted with `adapt_dag()` instead of being replayed blindly.

Execution is deliberately separated from live action. `DAGExecutor` walks the DAG in dependency order, dispatching through `ToolRegistry` and running commands inside `Sandbox`. After execution, `verify_plan()` in `src/agentic/verify.py` checks deliverables against criteria using evidence from the workdir. If a step fails, only that failed step is repaired, looping back through execution and verification, with at most three attempts. Once the plan is verified, `ApprovalGate` presents one human decision before any live action; rejection or timeout fails closed and returns the work to planning. Approved work is executed by `PlanRunMixin._execute_plan()`, after which successful DAGs and experiences are persisted through `DagStore.learn()` and `Memory.record()`, so later similar goals can recall and adapt them.