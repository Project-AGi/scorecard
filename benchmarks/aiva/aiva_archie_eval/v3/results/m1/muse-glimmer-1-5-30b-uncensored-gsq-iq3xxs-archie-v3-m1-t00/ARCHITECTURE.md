# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal - src/system/main.py"] --> Main["main.py entry point"]
    Main --> Runtime["src/system/runtime.py runtime construction"]
    Runtime --> GoalRunner["GoalRunner - src/agentic/loop.py"]
    Runtime --> Sandbox["Sandbox - src/capabilities/sandbox.py"]
    Runtime --> Memory["Memory - src/memory/memory.py"]
    Runtime --> ApprovalGate["ApprovalGate - src/interface/approval.py"]

    GoalRunner --> ModeDecision{"Mode: Ask, Plan, or Execute?"}
    ModeDecision -->|Ask| Interview["InterviewRunner - src/agentic/interview.py"]
    ModeDecision -->|Attached spec| SpecLoad["load_attached_spec - interview.py"]
    ModeDecision -->|Plan or Execute| ResearchStage["Research and recall"]
    Interview --> Spec["Spec - src/agentic/spec.py"]
    SpecLoad --> Spec
    Spec --> ResearchStage

    ResearchStage --> Researcher["Researcher - src/agentic/research.py"]
    ResearchStage --> MemoryRecall["Memory recall - PlanningMixin._memory_context"]
    MemoryRecall --> Memory
    Researcher --> Planning["PlanningMixin._plan - src/agentic/planning.py"]
    Memory --> Planning

    Planning --> ReplanDecision{"Research and replan needed?"}
    ReplanDecision -->|Yes| Researcher
    ReplanDecision -->|No| DAGStage["DAG - src/agentic/dag.py"]
    Planning --> DAGStage
    DAGStage --> PlanRun["PlanRunMixin._execute_plan - src/agentic/plan_run.py"]
    PlanRun --> SandboxExec["Sandbox execution - Sandbox.run"]
    Sandbox --> SandboxExec
    SandboxExec --> Verify["verify_plan - src/agentic/verify.py"]
    Verify --> VerifyDecision{"Verified?"}
    VerifyDecision -->|No, repair failed steps| SandboxExec
    VerifyDecision -->|Yes| Approval["ApprovalGate.ask"]
    ApprovalGate --> Approval
    Approval --> ApprovalDecision{"Approved?"}
    ApprovalDecision -->|Yes| LiveExec["Live execution of approved actions"]
    ApprovalDecision -->|No or timeout, fail closed| NoLive["No live action"]
    LiveExec --> LiveVerify{"Live verification passed?"}
    LiveVerify -->|No| Rollback["Rollback on failure"]
    LiveVerify -->|Yes| LearnStage["Learn"]
    Rollback --> LearnStage
    NoLive --> LearnStage
    LearnStage --> DagStore["DagStore.learn - src/agentic/dag_store.py"]
    LearnStage --> MemoryRecord["Memory.record"]
    MemoryRecord --> Memory
    DagStore --> Adapt["adapt_experience / adapt_dag - src/agentic/adapt.py"]
    Adapt --> Planning
    LearnStage --> Completion["Completion"]
```

## How it works

Aidon starts through `src/system/main.py`, which uses `src/system/runtime.py` to construct the model client, sandbox, memory, approval gate, researcher, and governor before creating a `GoalRunner` from `src/agentic/loop.py`. The goal may arrive with a verified `Spec` from `src/agentic/spec.py`; in Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user and saves that spec, while an attached spec sheet can also be loaded directly.

`GoalRunner` then plans through `PlanningMixin` in `src/agentic/planning.py`. Planning can consult `Researcher` in `src/agentic/research.py` for sourced facts and `Memory` in `src/memory/memory.py` for recalled episodes and knowledge, and it can research and replan when needed. The resulting work is represented as a DAG in `src/agentic/dag.py`, with dependencies, deliverables, and acceptance criteria.

Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and runs steps in `Sandbox` from `src/capabilities/sandbox.py`. After sandbox execution, `verify_plan` in `src/agentic/verify.py` checks deliverables against criteria by evidence rather than assertion. Failed steps are repaired and re-executed, looping back through the sandbox, up to the attempt limit defined in `run_types.py`. Only verified work reaches `ApprovalGate` in `src/interface/approval.py`; approval is fail-closed on timeout, so unapproved work does not go live. Approved actions execute live, are verified again, and roll back on failure.

On completion, Aidon learns: `DagStore` in `src/agentic/dag_store.py` persists eligible successful DAGs and `Memory` records the run. Later, `adapt.py` can adapt a saved experience or DAG to a similar new goal instead of planning from scratch, closing the loop from learning back into planning.