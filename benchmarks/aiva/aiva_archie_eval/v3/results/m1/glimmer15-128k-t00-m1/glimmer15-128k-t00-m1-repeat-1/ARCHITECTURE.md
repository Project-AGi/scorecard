# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>src/system/main.py"] --> Runtime["Runtime setup<br/>src/system/runtime.py"]
    Runtime --> Runner["GoalRunner.run<br/>src/agentic/loop.py"]

    Runner --> ModeCheck{"Mode?<br/>Plan / Ask / Execute"}
    ModeCheck -->|"Ask"| Interview["InterviewRunner<br/>src/agentic/interview.py"]
    Interview --> SpecCheck{"Spec verified?<br/>src/agentic/spec.py"}
    SpecCheck -->|"No"| Interview
    SpecCheck -->|"Yes"| Recall
    ModeCheck -->|"Plan or Execute"| Recall["Recall and research<br/>src/memory/memory.py + src/agentic/research.py"]

    Recall --> Planning["PlanningMixin._plan<br/>src/agentic/planning.py"]
    Planning --> DAG["DAG construction<br/>src/agentic/dag.py"]
    DAG --> Executor["DAGExecutor.execute<br/>src/agentic/dag_executor.py"]
    Executor --> PlanRun["_execute_plan<br/>src/agentic/plan_run.py"]
    PlanRun --> SandboxExec["Sandbox + ToolRegistry<br/>src/capabilities/sandbox.py + src/capabilities/tools.py"]
    SandboxExec --> VerifyCheck{"verify_plan passes?<br/>src/agentic/verify.py"}
    VerifyCheck -->|"No, attempts remain"| SandboxExec
    VerifyCheck -->|"No, attempts exhausted"| RepairPlan["Repair / replan<br/>src/agentic/planning.py"]
    RepairPlan --> PlanRun
    VerifyCheck -->|"Yes"| Approval["ApprovalGate.ask<br/>src/interface/approval.py"]
    Approval --> ApprovalCheck{"Human approves?<br/>fail-closed on timeout"}
    ApprovalCheck -->|"No"| EndRejected["Run ends without live action"]
    ApprovalCheck -->|"Yes"| Live["Live execution of approved actions<br/>src/agentic/loop.py"]
    Live --> Learn["Learn and persist<br/>src/agentic/dag_store.py + src/memory/memory.py"]
    Learn --> Done["Completion reported<br/>src/agentic/loop.py"]
    Live -->|"Failure"| Rollback["Rollback on failure<br/>src/agentic/loop.py"]
    Rollback --> Done
```

## How it works

Aidon starts from a user goal entered through `src/system/main.py`. Runtime helpers in `src/system/runtime.py` construct the shared pieces used by a run: a sandbox, an approval gate, a governor, memory, and research support. The central coordinator is `GoalRunner` in `src/agentic/loop.py`; its `run` method receives the goal and optional spec, research report, and live actions, then drives planning, sandboxed execution, verification, approval, and learning.

In Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user and builds a verified specification using `src/agentic/spec.py`. Plan mode is the default path, while Execute mode can proceed more directly. Before planning, Aidon may recall prior episodes and knowledge through `src/memory/memory.py` and gather sourced facts through `src/agentic/research.py`, so planning is informed by evidence rather than only by model assertion.

Planning is handled by `PlanningMixin` in `src/agentic/planning.py`, which can also research and replan when a plan needs correction. Plans are represented as a DAG in `src/agentic/dag.py`, with nodes, dependencies, deliverables, and acceptance criteria. `DAGExecutor` in `src/agentic/dag_executor.py` executes that structure and supports checkpoints for resume. At plan level, `PlanRunMixin` in `src/agentic/plan_run.py` coordinates validation, repair, and execution, bounded by attempt limits defined in `src/agentic/run_types.py`.

Sandboxed work runs through `Sandbox` in `src/capabilities/sandbox.py` and `ToolRegistry` in `src/capabilities/tools.py`, keeping unproven work isolated. Results are checked by `verify_plan` in `src/agentic/verify.py`; failed steps can be repaired and retried, and planning can be revisited when attempts are exhausted. Only after verification does the human decision occur through `ApprovalGate` in `src/interface/approval.py`, which fails closed on timeout. Approved live actions then run, with rollback on failure, and successful workflows are persisted through `src/agentic/dag_store.py` and memory so similar goals can recall and adapt them.