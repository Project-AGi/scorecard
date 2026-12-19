# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>src/system/main.py"] --> Runtime["Runtime construction<br/>src/system/runtime.py"]
    Runtime --> GoalRunner["GoalRunner.run<br/>src/agentic/loop.py"]
    GoalRunner --> ModeDecision{"Mode?<br/>Plan, Ask, or Execute"}

    ModeDecision -->|"Ask"| Interview["InterviewRunner<br/>src/agentic/interview.py"]
    Interview --> Spec["Spec verification<br/>src/agentic/spec.py"]
    Spec --> SpecDecision{"Spec verified?"}
    SpecDecision -->|"No"| Interview
    SpecDecision -->|"Yes"| Research

    ModeDecision -->|"Plan or Execute"| Research["Research and recall<br/>src/agentic/research.py<br/>src/memory/memory.py"]
    Research --> Planning["PlanningMixin._plan<br/>src/agentic/planning.py"]
    Planning --> DagModel["DAG construction<br/>src/agentic/dag.py"]
    DagModel --> DagDecision{"DAG valid?"}
    DagDecision -->|"No"| Planning
    DagDecision -->|"Yes"| PlanRun["PlanRunMixin._execute_plan<br/>src/agentic/plan_run.py"]

    PlanRun --> DagExecutor["DAGExecutor<br/>src/agentic/dag_executor.py"]
    DagExecutor --> Sandbox["Sandbox execution<br/>src/capabilities/sandbox.py"]
    Sandbox --> Tools["ToolRegistry<br/>src/capabilities/tools.py"]
    Tools --> Verify["verify_plan<br/>src/agentic/verify.py"]
    Verify --> VerifyDecision{"Steps verified?"}
    VerifyDecision -->|"No, attempts remain"| PlanRun
    VerifyDecision -->|"Yes"| Approval["ApprovalGate<br/>src/interface/approval.py"]
    VerifyDecision -->|"No, attempts exhausted"| Completion["Run report<br/>src/agentic/loop.py"]

    Approval --> ApprovalDecision{"Human approves?"}
    ApprovalDecision -->|"No or timeout"| Completion
    ApprovalDecision -->|"Yes"| Live["Approved live actions<br/>src/agentic/loop.py"]
    Live --> Learn["Persist DAG and memory<br/>src/agentic/dag_store.py<br/>src/memory/memory.py"]
    Learn --> Completion
    Learn --> Adapt["Adapt saved workflow<br/>src/agentic/adapt.py"]
    Adapt --> Research
```

## How it works

Aidon starts from a single user goal entered through `src/system/main.py`. Runtime helpers in `src/system/runtime.py` construct the model client, sandbox, approval gate, memory, researcher, and governor before handing control to `GoalRunner` in `src/agentic/loop.py`. This keeps entry, construction, and execution separate while preserving one goal-execution path.

The first branch is mode. Plan mode is the default path to research and planning. Ask mode uses `InterviewRunner` in `src/agentic/interview.py` to interview the user and produce a specification checked by `Spec` in `src/agentic/spec.py`; an unverified specification loops back for more exchange. Execute mode proceeds directly into the same research, planning, and execution machinery.

Before planning, Aidon gathers evidence and prior experience. `Researcher` in `src/agentic/research.py` fetches sourced material, while `Memory` in `src/memory/memory.py` recalls relevant episodes and knowledge. `PlanningMixin` in `src/agentic/planning.py` then builds a plan as a directed acyclic graph using `DAG` in `src/agentic/dag.py`, recording dependencies, deliverables, and acceptance criteria rather than a loose list. An invalid DAG returns to planning.

Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and `DAGExecutor` in `src/agentic/dag_executor.py`. Work runs inside `Sandbox` in `src/capabilities/sandbox.py`, using the confined tools exposed by `ToolRegistry` in `src/capabilities/tools.py`. Results are checked by `verify_plan` in `src/agentic/verify.py`; failed steps loop back for repair while attempts remain, up to the configured maximum of three attempts.

Only verified work reaches the human decision point. `ApprovalGate` in `src/interface/approval.py` asks for approval before live actions, failing closed on timeout or rejection. Approved actions run through the goal runner, after which successful workflows are persisted through `DagStore` in `src/agentic/dag_store.py` and `Memory`. Later goals can recall and adapt those saved workflows with `adapt_experience` in `src/agentic/adapt.py`, closing the loop from completion back to research and planning.