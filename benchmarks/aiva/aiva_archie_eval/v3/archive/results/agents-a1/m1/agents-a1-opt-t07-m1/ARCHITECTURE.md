# Architecture

## Diagram

```mermaid
flowchart TD
    Start([User Goal]) --> Main[src/system/main.py]
    Main --> Runner[src/agentic/loop.py: GoalRunner]
    
    Runner --> Mode{Mode Selection}
    Mode -->|Ask| Interview[src/agentic/interview.py: InterviewRunner]
    Mode -->|Plan| Research[src/agentic/research.py: Researcher]
    
    Interview --> Research
    Research --> Planning[src/agentic/planning.py: PlanningMixin]
    Planning --> DAG[src/agentic/dag.py: DAG]
    
    DAG --> Execute[src/agentic/dag_executor.py: DAGExecutor]
    Execute --> Sandbox[src/capabilities/sandbox.py: Sandbox]
    Sandbox --> Verify{Verify Plan}
    
    Verify -->|Pass| Approval[src/interface/approval.py: ApprovalGate]
    Verify -->|Fail| Repair{Repair Loop}
    Repair -->|Retry| Planning
    Repair -->|Max Exceeded| Fail([Goal Failed])
    
    Approval -->|Approve| LiveExec[src/agentic/dag_executor.py: DAGExecutor]
    Approval -->|Reject| Fail
    
    LiveExec --> Sandbox
    LiveExec --> Learn[src/agentic/learn_cycle.py: run_learn_cycle]
    Learn --> End([Goal Complete])
```

## How it works

Aidon's architecture is built around a central goal-execution loop that ensures safety and verifiability. The process starts with `src/system/main.py`, which initializes the `GoalRunner` class found in `src/agentic/loop.py`. This runner coordinates the entire lifecycle, beginning with mode selection—either Ask mode to refine the goal or Plan mode to proceed. Once the goal is clear, the agent performs research using `src/agentic/research.py` to gather facts with sources.

Planning transforms the goal into a Directed Acyclic Graph (DAG) via `src/agentic/dag.py`, defining dependencies and acceptance criteria. Before any live action, steps are executed in a sandboxed environment using `src/capabilities/sandbox.py`. The `verify.py` module checks if deliverables meet criteria. If verification fails, the system enters a repair loop, returning to planning for at most three attempts. Once verified, the flow reaches the `ApprovalGate` in `src/interface/approval.py`, requiring human consent before live execution. Upon approval, the DAG runs in a live context. Finally, successful workflows are persisted in the `learn_cycle` for future reuse, enabling the agent to adapt and save tokens on similar tasks. This structure ensures autonomy never outruns user consent and keeps execution verifiable.