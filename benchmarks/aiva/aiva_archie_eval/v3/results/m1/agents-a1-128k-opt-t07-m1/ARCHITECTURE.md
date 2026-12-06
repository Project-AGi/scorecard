# Architecture

## Diagram

```mermaid
flowchart TD
    Start((User Goal)) --> Main[src/system/main.py]
    Main --> Loop[src/agentic/loop.py]
    
    Loop --> Mode{Mode Decision}
    Mode -->|Ask| Interview[src/agentic/interview.py]
    Interview --> Spec[src/agentic/spec.py]
    Spec --> Loop
    
    Mode -->|Plan| Research[src/agentic/research.py]
    Research --> Planning[src/agentic/planning.py]
    Planning --> DAG[src/agentic/dag.py]
    DAG --> Executor[src/agentic/dag_executor.py]
    Executor --> Sandbox[src/capabilities/sandbox.py]
    Sandbox --> Verify[src/agentic/verify.py]
    
    Verify --> Success{Success?}
    Success -->|No| Adapt[src/agentic/adapt.py]
    Adapt --> Executor
    Success -->|Yes| Approval[src/interface/approval.py]
    Approval --> Approved{Approved?}
    Approved -->|No| End((Fail Closed))
    Approved -->|Yes| Learn[src/agentic/learn_cycle.py]
    Learn --> Store[src/agentic/dag_store.py]
    Store --> End
    End --> Loop
```

## How it works

Aidon operates as a goal-execution agent centered around the `GoalRunner` class in `src/agentic/loop.py`. The system begins by accepting a user goal, which it routes through a mode decision. If the user selects Ask mode, the agent conducts an interview via `src/agentic/interview.py` to generate a verified specification in `src/agentic/spec.py`. Otherwise, it proceeds to research using `src/agentic/research.py` to gather facts with sources.

Next, the agent constructs a Directed Acyclic Graph (DAG) representing the plan in `src/agentic/planning.py` and `src/agentic/dag.py`. This DAG structure ensures that steps have defined dependencies, deliverables, and acceptance criteria. Execution happens inside `src/capabilities/sandbox.py`, which provides isolation. Each step is verified by `src/agentic/verify.py` before moving to the next. If a step fails, the agent attempts repair via `src/agentic/adapt.py`, looping back to execution for up to three attempts.

Before any live action is taken, the flow passes through `src/interface/approval.py`, requiring human approval to ensure safety. Once approved and executed successfully, the workflow is persisted via `src/agentic/learn_cycle.py` and `src/agentic/dag_store.py`. This allows the agent to recall and adapt successful workflows for future similar goals, creating a continuous learning loop while maintaining strict security boundaries and sandboxed execution.