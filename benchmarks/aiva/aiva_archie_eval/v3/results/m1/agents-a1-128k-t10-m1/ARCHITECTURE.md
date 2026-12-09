# Architecture

## Diagram

```mermaid
flowchart TD
    Start["User Goal (SRC/Config/main.py)"]
    GoalRunner["GoalRunner (IC/src/agentic/loop.py)"]
    Interview["Interview Runner (IC/src/agentic/interview.py)"]
    Spec["Spec Parser (IC/src/agentic/spec.py)"]
    Research["Researcher (IC/src/agentic/research.py)"]
    Planning["Planning (IC/src/agentic/planning.py)"]
    DAG["DAG (IC/src/agentic/dag.py)"]
    Approval["Approval Gate (SRC/interface/approval.py)"]
    Executor["DAG Executor (IC/src/agentic/dag_executor.py)"]
    Sandbox["Sandbox (IC/src/capabilities/sandbox.py)"]
    Verify["Verify (IC/src/agentic/verify.py)"]
    Fix["Repair/Plan (IC/src/agentic/plan_execution.py)"]
    Store["DAG Store (IC/src/agentic/dag_store.py)"]
    Learn["Learn Cycle (IC/src/agentic/learn_cycle.py)"]

    Start --> GoalRunner
    GoalRunner --> PlanCheck{Plan Exists?}
    PlanCheck -- No --> Interview --> Spec --> Planning
    PlanCheck -- Yes --> Research --> Planning
    
    Planning --> DAG
    
    DAG --> Approval
    Approval -- Host Exits Human --> GoalRunner
    Approval -- Approved --> Executor
    Executor --> Sandbox
    Sandbox --> Verify
    Verify -- Fail --> Fix --> PlanCheck
    Validate{Validation OK?}
    PlanCheck -- OK --> Validate
    Validate -- No --> Repair{Max Attempts?}
    Repair -- No --> PlanCheck
    
    Verify -- Success --> Store
    Store --> Learn
```

## How it works

Aidon’s goal-execution architecture is built around a central orchestrator, the `GoalRunner` class found in `src/agentic/loop.py`. This orchestrator manages the lifecycle from the moment a goal is injected to the final completion of a task. Upon receiving a goal, the system first determines if a verified specification is needed. If the `Interview` pipeline is active (as per `src/agentic/interview.py`), or if an attached spec sheet is provided, the input is refined into a structured `Spec` model (`src/agentic/spec.py`). This ensures the agent understands precise constraints before planning begins.

Next, the `Researcher` class (`src/agentic/research.py`) fetches factual data from external sources to reduce hallucinations. This context feeds into the `Planning` mixin (`src/agentic/planning.py`), which formulates a plan represented as a Directed Acyclic Graph (DAG) (`src/agentic/dag.py`). Unlike a linear list, this DAG captures dependencies and deliverables, allowing the agent to repair specific failed steps rather than replanning entirely.

Safety is enforced at execution. Before any live action, the `ApprovalGate` (`src/interface/approval.py`) presents a decision card to the human owner. Once approved, the `DAGExecutor` (`src/agentic/dag_executor.py`) dispatches tasks into the `Sandbox` (`src/capabilities/sandbox.py`), ensuring process isolation. Post-execution, the `verify_plan` function (`src/agentic/verify.py`) checks results against acceptance criteria. Failures trigger a repair loop with limited attempts, ensuring the system stabilizes. Finally, successful workflows are persisted via `DagStore` (`src/agentic/dag_store.py`) and the `LearnCycle` (`src/agentic/learn_cycle.py`) enables the agent to recall and adapt past workflows for future efficiency.