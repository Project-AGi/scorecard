# Architecture

## Diagram

```mermaid
flowchart TD
    Start([Start]) --> ["main.py"]
    ["main.py"] --> ["loop.py"]
    ["loop.py"] --> {"Mode Selection: Interview or Plan"}
    
    {"Mode Selection: Interview or Plan"} -->|Interview| ["interview.py"]
    {"Mode Selection: Interview or Plan"} -->|Plan| ["planning.py"]
    
    ["interview.py"] --> ["spec.py"]
    ["spec.py"] --> ["planning.py"]
    
    ["planning.py"] --> ["dag.py"]
    ["dag.py"] --> {"Adapt Workflow?"}
    {"Adapt Workflow?"} -->|Yes| ["adapt.py"]
    {"Adapt Workflow?"} -->|No| ["dag_executor.py"]
    ["adapt.py"] --> ["dag.py"]
    
    ["dag_executor.py"] --> ["sandbox.py"]
    ["sandbox.py"] --> {"Verification"}
    
    {"Verification"} -->|Pass| {"Approval Gate"}
    {"Verification"} -->|Fail| ["plan_run.py"]
    ["plan_run.py"] --> {"Repair Limit Exceeded?"}
    {"Repair Limit Exceeded?"} -->|No| ["dag_executor.py"]
    {"Repair Limit Exceeded?"} -->|Yes| ["approval.py"]
    
    {"Approval Gate"} -->|Reject| End([End])
    {"Approval Gate"} -->|Approve| ["capabilities/live.py"]
    ["capabilities/live.py"] --> ["dag_store.py"]
    ["dag_store.py"] --> ["learn_cycle.py"]
    ["learn_cycle.py"] --> End([End])
```

## How it works

Aidon functions as a closed-loop autonomous agent designed to execute complex goals safely and verifiably. The process begins at `main.py`, which initializes the `GoalRunner` in `loop.py`. Depending on the user's input, the system either enters an Interview mode via `interview.py` to refine requirements into a `Spec`, or it proceeds directly to planning.

The planning phase, handled by `planning.py`, constructs a Directed Acyclic Graph (DAG) in `dag.py`. The system checks if a similar past workflow exists; if so, it uses `adapt.py` to generalize and instantiate the new plan, otherwise it creates a fresh DAG. This DAG is then executed by `dag_executor.py` within an isolated environment provided by `sandbox.py`.

Every step is validated by `verify.py`. If verification fails, `plan_run.py` coordinates repairs, up to a maximum of three attempts, looping back to execution. Once steps pass verification, the `ApprovalGate` in `approval.py` requires human consent before any live action occurs. If approved, live execution runs via `capabilities/live.py`. Finally, successful workflows are persisted in `dag_store.py`, and a background `learn_cycle.py` updates the skill library, ensuring the agent improves over time without redundant planning.