# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>src/system/main.py"] --> Runtime["Runtime construction<br/>src/system/runtime.py"]
    Runtime --> GoalRunner["GoalRunner.run<br/>src/agentic/loop.py"]
    GoalRunner --> ModeCheck{"Ask mode<br/>or spec needed?"}
    ModeCheck -->|Yes| Interview["InterviewRunner<br/>src/agentic/interview.py"]
    Interview --> Spec["Verified Spec<br/>src/agentic/spec.py"]
    Spec --> GoalRunner
    ModeCheck -->|No| Recall["Memory recall<br/>src/memory/memory.py"]
    Recall --> Research["Researcher<br/>src/agentic/research.py"]
    Research --> Planning["PlanningMixin._plan<br/>src/agentic/planning.py"]
    Planning --> DagBuild["DAG<br/>src/agentic/dag.py"]
    DagBuild --> PlanRun["PlanRunMixin._execute_plan<br/>src/agentic/plan_run.py"]
    PlanRun --> StepCheck{"Step ready<br/>in DAG order?"}
    StepCheck -->|Yes| Sandbox["Sandbox execution<br/>src/capabilities/sandbox.py"]
    Sandbox --> Verify["verify_plan<br/>src/agentic/verify.py"]
    Verify --> VerifyCheck{"Verification<br/>passed?"}
    VerifyCheck -->|No, attempts remain| Repair["Repair failed step<br/>src/agentic/plan_run.py"]
    Repair --> Sandbox
    VerifyCheck -->|Yes| ApprovalCheck{"Live action<br/>requiring approval?"}
    ApprovalCheck -->|Yes| Gate["ApprovalGate.ask<br/>src/interface/approval.py"]
    Gate --> Approved{"Human<br/>approved?"}
    Approved -->|Yes| LiveStep["Approved live step<br/>src/agentic/plan_run.py"]
    Approved -->|No or timeout| StopRun["Stop run<br/>src/agentic/loop.py"]
    ApprovalCheck -->|No| LiveStep
    LiveStep --> CompleteCheck{"All DAG<br/>steps done?"}
    CompleteCheck -->|No| StepCheck
    CompleteCheck -->|Yes| Learn["Persist DAG and memory<br/>src/agentic/dag_store.py<br/>src/memory/memory.py"]
    Learn --> Done["Run complete<br/>src/agentic/loop.py"]
```

## How it works

Aidon executes a goal through a single, supervised loop rather than a loose chain of model calls. Entry is in `src/system/main.py`, which uses helpers in `src/system/runtime.py` to construct the model client, sandbox, approval gate, memory, researcher, and governor before handing control to `GoalRunner` in `src/agentic/loop.py`. That separation keeps startup wiring distinct from the goal loop itself.

When a goal needs clarification, `InterviewRunner` in `src/agentic/interview.py` conducts the interview and produces a `Spec` in `src/agentic/spec.py`, so planning starts from verified requirements rather than assumptions. In the main path, `GoalRunner` recalls prior context through `src/memory/memory.py`, gathers sourced evidence with `Researcher` in `src/agentic/research.py`, and then `PlanningMixin` in `src/agentic/planning.py` builds a plan represented as a DAG in `src/agentic/dag.py`. The DAG makes dependencies, deliverables, and acceptance criteria explicit, and `src/agentic/adapt.py` supports adapting a saved workflow instead of replaying it blindly.

Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py`. Steps run through `Sandbox` in `src/capabilities/sandbox.py` and are checked by `verify_plan` in `src/agentic/verify.py`, which inspects deliverables against criteria. Only failed steps are repaired, within bounded attempts, so the loop cycles locally instead of restarting the whole plan. Consequential live actions pass through `ApprovalGate` in `src/interface/approval.py` before proceeding, and the gate is fail-closed on timeout. On success, `DagStore` in `src/agentic/dag_store.py` and memory persist the workflow for recall and adaptation. Budgets and governor checks in `src/agentic/governor.py` and related run types bound model calls, tokens, and learns, keeping autonomy constrained by evidence, verification, and human approval.