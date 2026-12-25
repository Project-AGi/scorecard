# Architecture

## Diagram

```mermaid
flowchart TD
    Start((User Goal)) -->|launch| Main["src/system/main.py"]
    Main --> GoalRunner["src/agentic/loop.py"]
    GoalRunner --> Interview{Interview Mode?}
    Interview -- Yes --> Interviewer["src/agentic/interview.py"]
    Interview --> Spec["src/agentic/spec.py"]
    GoalRunner --> Planning["src/agentic/planning.py"]
    Spec --> Planning
    Planning --> Research["src/agentic/research.py"]
    Research --> Planning
    Planning --> DAG["src/agentic/dag.py"]
    DAG --> Executor["src/agentic/dag_executor.py"]
    Executor --> Sandbox["src/capabilities/sandbox.py"]
    Sandbox --> Verify["src/agentic/verify.py"]
    Verify --> Pass{Pass?}
    Pass -- No --> Repair["src/agentic/plan_run.py"]
    Repair --> Executor
    Pass -- Yes --> Approval["src/interface/approval.py"]
    Approval --> Approved{User Approve?}
    Approved -- No --> End((End))
    Approved -- Yes --> Loop[GoalRunner]
    GoalRunner --> Store["src/agentic/dag_store.py"]
    Store --> Memory["src/memory/memory.py"]
    Memory --> Adapt["src/agentic/adapt.py"]
    Adapt --> GoalRunner
```

## How it works

The Aidon architecture is built around a central goal execution loop defined in `src/agentic/loop.py`. When a user submits a goal through the command line or WebUI, `src/system/main.py` initializes the `GoalRunner`. This runner first determines if the goal requires clarification. If so, `src/agentic/interview.py` conducts an interview to produce a verified specification in `src/agentic/spec.py`. This spec drives the planning phase, where `src/agentic/planning.py` coordinates with `src/agentic/research.py` to gather factual sources before constructing a Directed Acyclic Graph (DAG) of steps in `src/agentic/dag.py`.

Execution proceeds via `src/agentic/dag_executor.py`, which runs each step inside `src/capabilities/sandbox.py` to ensure isolation. After every step, `src/agentic/verify.py` checks the delivered output against acceptance criteria. If verification fails, `src/agentic/plan_run.py` attempts repairs in a loop. Once verified, the human passes through `src/interface/approval.py` before final execution. Upon completion, the workflow is persisted in `src/agentic/dag_store.py` and the experience is indexed in `src/memory/memory.py`. This memory allows `src/agentic/adapt.py` to recall and adapt previous workflows for future goals, creating a continuous learning cycle that improves performance over time.