# Architecture

## Diagram

```mermaid
flowchart TD
    Start((User Goal)) --> main.py
    main.py --> loop.py
    loop.py --> interview.py
    interview.py --> spec.py
    loop.py --> memory.py
    loop.py --> planning.py
    planning.py --> dag.py
    dag.py --> dag_executor.py
    dag_executor.py --> sandbox.py
    sandbox.py --> verify.py
    verify.py --> plan_run.py
    plan_run.py --> |Repair| loop.py
    plan_run.py --> |Success| approval.py
    approval.py --> |Reject| End((Stop))
    approval.py --> |Approve| dag_store.py
    dag_store.py --> End
```

## How it works

Aidon's goal-execution architecture is centered on the `GoalRunner` class located in `loop.py`, which orchestrates the entire lifecycle from receiving a user request to final learning. The process begins in `main.py`, which initializes the runner and environment. If the user selects Ask mode, `interview.py` is invoked to generate a verified `spec.py`, otherwise the system proceeds directly to planning.

The core planning logic resides in `planning.py`, which consults `memory.py` for context and past experiences to construct a Directed Acyclic Graph (DAG) defined in `dag.py`. This workflow is then executed by `dag_executor.py` within a safe `sandbox.py` environment, ensuring isolation. After execution, `verify.py` checks deliverables against criteria, and `plan_run.py` manages repair attempts if verification fails, looping back to the start if necessary. Before any live action occurs, `approval.py` requires explicit human consent; if rejected, the run terminates. Upon approval, successful workflows are persisted to `dag_store.py` to enable future adaptation and learning.