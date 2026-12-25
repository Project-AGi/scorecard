# Architecture

## Diagram

```mermaid
flowchart TD
    M["src/system/main.py"] --> L["GoalRunner / src/agentic/loop.py"]
    L --> I{"Ask Mode?"}
    I -- Yes --> Int["src/agentic/interview.py"] -- Spec --> P
    I -- No --> P["Plan / src/agentic/planning.py"]
    L --> P
    P --> R["Research / src/agentic/research.py"]
    R --> P
    P --> D["DAG / src/agentic/dag.py"]
    D --> E["DAGExecutor / src/agentic/dag_executor.py"]
    E --> S["Sandbox / src/capabilities/sandbox.py"]
    S --> V["Verification / src/agentic/verify.py"]
    V --> A["ApprovalGate / src/interface/approval.py"]
    A -- Repair / Retry --> P
    A -- Fail / End --> M
    A -- Success --> Lc["LearnCycle / src/agentic/learn_cycle.py"]
    Lc --> S["Store DAG / src/agentic/dag_store.py"]
```

## How it works

The Aidon architecture functions as a closed-loop autonomous agent designed for safe and verifiable goal execution. The cycle begins at the entry point `src/system/main.py`, which initializes the `GoalRunner` class within `src/agentic/loop.py`. This runner manages the state of a goal session, branching into either an Ask Mode interview via `src/agentic/interview.py` to produce a verified specification or proceeding directly to Plan Mode using `src/agentic/planning.py`.

Planning involves constructing a Directed Acyclic Graph (DAG) defined in `src/agentic/dag.py`. Before execution, the system invokes `src/agentic/research.py` to gather external facts, ensuring the plan is grounded. The plan is then executed step-wise by `src/agentic/dag_executor.py`, isolated within a sandbox environment provided by `src/capabilities/sandbox.py`.

Verification is handled by `src/agentic/verify.py`, checking deliverables against acceptance criteria. A critical safety layer is `src/interface/approval.py`, which presents a decision card to the human user before live actions. If the user approves, the flow may loop back to the loop runner for continued execution or move to `src/agentic/learn_cycle.py` for learning. Failed steps trigger a repair loop back to planning, capped at three attempts. Successful runs are persisted in `src/agentic/dag_store.py` to adapt future workflows, enabling the system to learn and improve its capability library over time. This structure ensures that heavy LLM inference is scoped, sandboxed, and human-in-the-loop within a strict verification pipeline.