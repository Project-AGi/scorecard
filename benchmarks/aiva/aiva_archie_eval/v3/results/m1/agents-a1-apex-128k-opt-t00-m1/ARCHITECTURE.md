# Architecture

## Diagram

```mermaid
flowchart TD
    Start[User Goal] --> Main[src/system/main.py]
    Main --> Loop[src/agentic/loop.py]
    Loop --> Mode{Mode Selection}
    Mode -->|Ask| Interview[src/agentic/interview.py]
    Mode -->|Plan| Planning[src/agentic/planning.py]
    Interview --> Spec[src/agentic/spec.py]
    Planning --> Research[src/agentic/research.py]
    Spec --> Research
    Research --> DAG[src/agentic/dag.py]
    DAG --> Executor[src/agentic/dag_executor.py]
    Executor --> Sandbox[src/capabilities/sandbox.py]
    Sandbox --> Verify[src/agentic/verify.py]
    Verify --> Pass{Verification Pass?}
    Pass -->|Yes| Approval[src/interface/approval.py]
    Pass -->|No| Repair[src/agentic/plan_run.py]
    Repair --> Executor
    Approval --> Approved{Human Approved?}
    Approved -->|Yes| Learn[src/agentic/learn_cycle.py]
    Approved -->|No| End[End]
    Learn --> Store[src/agentic/dag_store.py]
    Store --> End
```

## How it works

Aidon’s architecture is built around a central goal-execution loop managed by the `GoalRunner` class in `src/agentic/loop.py`. This component acts as the orchestrator, coordinating the flow from the initial user goal received in `src/system/main.py` through to final delivery and learning. The system begins by selecting a mode: either an interview in `src/agentic/interview.py` to refine requirements into a verified spec in `src/agentic/spec.py`, or a direct planning path in `src/agentic/planning.py`.

Once the goal is defined, the system performs research using `src/agentic/research.py` to gather facts and context. This informs the construction of a Directed Acyclic Graph (DAG) in `src/agentic/dag.py`, which structures the workflow into steps with dependencies and deliverables. Execution is handled by `src/agentic/dag_executor.py`, which runs tasks inside an isolated environment provided by `src/capabilities/sandbox.py`.

Safety is enforced through a verification step in `src/agentic/verify.py`. If a step fails, `src/agentic/plan_run.py` coordinates repairs, looping back to execution. Before any live action takes place, `src/interface/approval.py` presents a decision card to the human owner, ensuring a fail-closed gate. Successful runs trigger the learning cycle in `src/agentic/learn_cycle.py`, which persists the DAG and new skills to `src/agentic/dag_store.py` for future reuse. This design ensures that autonomy is balanced with human oversight and verifiable results.