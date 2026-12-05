# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal[User Goal] --> Main[src/system/main.py]
    Main --> GoalRunner[src/agentic/loop.py]
    GoalRunner --> Mode{Mode Selection}
    Mode -->|Ask| Interview[src/agentic/interview.py]
    Mode -->|Plan| Research[src/agentic/research.py]
    Interview --> Spec[src/agentic/spec.py]
    Spec --> Research
    Research --> Memory[src/memory/memory.py]
    Research --> Planning[src/agentic/planning.py]
    Planning --> DAG[src/agentic/dag.py]
    DAG --> Verify[src/agentic/verify.py]
    Verify --> Sandbox[src/capabilities/sandbox.py]
    Sandbox --> Check{Verification Pass?}
    Check -->|No| Planning
    Check -->|Yes| Approval[src/interface/approval.py]
    Approval --> Decision{Human Decision}
    Decision -->|Reject| End[Goal Aborted]
    Decision -->|Approve| Executor[src/agentic/dag_executor.py]
    Executor --> LiveSandbox[Live Sandbox]
    Executor --> Learn[src/agentic/learn_cycle.py]
    Learn --> End
```

## How it works

Aidon's architecture is built around a central goal-execution loop managed by `src/agentic/loop.py`. The process begins when `src/system/main.py` receives a user goal and initializes the `GoalRunner`. Depending on the selected mode, the system either conducts an interview via `src/agentic/interview.py` to produce a verified specification in `src/agentic/spec.py`, or proceeds directly to planning. In both cases, the agent performs research using `src/agentic/research.py` and retrieves relevant context from `src/memory/memory.py`.

Planning occurs in `src/agentic/planning.py`, which constructs a Directed Acyclic Graph (DAG) represented by `src/agentic/dag.py`. This DAG defines steps, dependencies, and acceptance criteria. Before any live action, the plan is verified in `src/agentic/verify.py` using `src/capabilities/sandbox.py` to ensure deliverables meet criteria. If verification fails, the system attempts repairs by returning to planning, up to a limit.

Once verified, the plan passes through `src/interface/approval.py` for human review. If approved, `src/agentic/dag_executor.py` executes the DAG in a live sandbox environment. Upon successful completion, `src/agentic/learn_cycle.py` persists the workflow and skills for future reuse. This structure ensures safety through sandboxing, verification, and human-in-the-loop approval.