# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal"] --> M["src/system/main.py"]
    M --> G["GoalRunner.run() — src/agentic/loop.py"]
    G --> MODE{"Mode: Ask interview, Plan, or Execute?"}

    MODE -->|"Ask"| I["InterviewRunner — src/agentic/interview.py"]
    I --> S["Spec.verify() — src/agentic/spec.py"]
    S --> SPEC_OK{"Spec verified?"}
    SPEC_OK -->|"No"| I
    SPEC_OK -->|"Yes"| R

    MODE -->|"Plan or Execute"| R
    R["Researcher — src/agentic/research.py and Memory recall — src/memory/memory.py"]
    R --> P["PlanningMixin._plan() — src/agentic/planning.py"]
    P --> D["DAG — src/agentic/dag.py"]
    D --> GOV{"Governor check — src/agentic/governor.py"}
    GOV -->|"Within budget"| E["PlanRunMixin._execute_plan() — src/agentic/plan_run.py"]
    GOV -->|"Fail closed"| STOP1["Stop run"]
    E --> SB["Sandbox — src/capabilities/sandbox.py"]
    SB --> T["ToolRegistry — src/capabilities/tools.py"]
    T --> V["verify_plan() — src/agentic/verify.py"]
    V --> VOK{"Verification passed?"}
    VOK -->|"No: repair failed steps"| E
    VOK -->|"Yes"| A["ApprovalGate.ask() — src/interface/approval.py"]
    A --> AOK{"Human approves?"}
    AOK -->|"Reject or timeout"| STOP2["Stop: no live action"]
    AOK -->|"Approve"| LIVE["Live execution of approved steps"]
    LIVE --> LEARN["RunFinalization and DagStore.learn() — src/agentic/dag_store.py"]
    LEARN --> MEM["Persist to Memory — src/memory/memory.py"]
    MEM --> DONE["Completion"]
```

## How it works

Aidon turns a plain-language goal into a checked, human-approved sequence of actions rather than a single unguarded model response. Entry through `src/system/main.py` constructs the runtime pieces — a model client, a `Sandbox`, an approval gate, memory, and a budget governor — and hands the goal to `GoalRunner` in `src/agentic/loop.py`. That runner composes several mixins, including planning, plan execution, tool dispatch, and run finalization, so the same loop can interview, plan, execute, verify, and learn without leaving one orchestrating component.

The first branch is mode. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` collects missing details conversationally and produces a `Spec` in `src/agentic/spec.py`; the spec is verified before planning proceeds, looping back for more questions when it is incomplete. Plan mode is the default path and proceeds directly toward research and planning. Before planning, `Researcher` in `src/agentic/research.py` and recall through `src/memory/memory.py` supply source-backed context and past episodes, so facts are tied to sources and reusable workflows can be recalled or adapted through `src/agentic/dag.py` and `src/agentic/adapt.py`.

Planning produces a DAG of steps with dependencies, deliverables, and acceptance criteria. Execution then runs under a governor check and inside the `Sandbox` in `src/capabilities/sandbox.py`, using the confined tools exposed by `ToolRegistry` in `src/capabilities/tools.py`. After execution, `verify_plan()` in `src/agentic/verify.py` checks deliverables against criteria by evidence. Failed steps loop back for repair within the plan-run limits rather than restarting blindly. Only after verification does the flow reach `ApprovalGate` in `src/interface/approval.py`: a human decision is required before any live action, and rejection or timeout fails closed. Approved steps are executed live, and successful work is persisted through DAG storage and memory so a similar future goal can reuse and adapt the workflow instead of planning from scratch.