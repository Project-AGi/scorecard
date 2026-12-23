# Architecture

Aidon is an autonomous agent that turns a plain-language goal into a verified, human-approved result. A user can enter a goal through the command line, WebUI, WhatsApp, or Slack. The entry point is `src/system/main.py`, which builds the runtime through `src/system/runtime.py`, loads configuration from `src/system/config.py`, and creates the model client from `src/system/model_client.py`. The central execution object is `GoalRunner` in `src/agentic/loop.py`. It coordinates interviewing, research, planning, sandbox execution, verification, approval, live execution, and learning, using the mixins in `src/agentic/planning.py`, `src/agentic/plan_run.py`, `src/agentic/plan_execution.py`, and related modules.

Plans are represented as DAGs in `src/agentic/dag.py`, with steps, dependencies, deliverables, and acceptance criteria. Past successful workflows can be recalled and adapted through `src/agentic/adapt.py` and stored with `src/agentic/dag_store.py`. Work is first executed in an isolated workdir by `Sandbox` in `src/capabilities/sandbox.py` and tools in `src/capabilities/tools.py`, then checked by code in `src/agentic/verify.py`. Failed steps are repaired, with a bounded number of attempts, before a human decision is requested through `ApprovalGate` in `src/interface/approval.py`. Only approved work proceeds live, and failures can trigger rollback. Finally, the DAG and memory are persisted so a later similar goal can reuse the workflow.

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>src/system/main.py"] --> Runtime["Runtime construction<br/>src/system/runtime.py"]
    Runtime --> ModelClient["ModelClient<br/>src/system/model_client.py"]
    Runtime --> GoalRunner["GoalRunner.run()<br/>src/agentic/loop.py"]
    GoalRunner --> ModeChoice{"Mode: Ask, Plan, or Execute?"}
    ModeChoice -->|Ask| Interview["InterviewRunner.start_from_message()<br/>src/agentic/interview.py"]
    Interview --> SpecVerify{"Spec.verify()<br/>src/agentic/spec.py"}
    SpecVerify -->|Not verified| Interview
    SpecVerify -->|Verified| ResearchRecall
    ModeChoice -->|Plan or Execute| ResearchRecall["Research and recall<br/>src/agentic/research.py and src/memory/memory.py"]
    ResearchRecall --> Planning["PlanningMixin._plan()<br/>src/agentic/planning.py"]
    Planning --> DAGBuild["DAG construction and validation<br/>src/agentic/dag.py"]
    DAGBuild --> PlanCheck{"verify_plan()<br/>src/agentic/verify.py"}
    PlanCheck -->|Needs research or repair| Replan["PlanningMixin._research_and_replan()<br/>src/agentic/planning.py"]
    Replan --> Planning
    PlanCheck -->|Plan valid| SandboxExec["Sandbox execution<br/>src/capabilities/sandbox.py and src/capabilities/tools.py"]
    SandboxExec --> StepCheck{"Sandbox step verified?"}
    StepCheck -->|Failed and attempts remain| Repair["Repair failed steps<br/>src/agentic/plan_run.py"]
    Repair --> SandboxExec
    StepCheck -->|Passed| Approval["ApprovalGate.ask()<br/>src/interface/approval.py"]
    Approval --> ApprovalChoice{"Approved?"}
    ApprovalChoice -->|Rejected or timeout| EndRejected["Run stops before live action<br/>src/agentic/loop.py"]
    ApprovalChoice -->|Approved| LiveExec["Live execution<br/>src/agentic/plan_run.py"]
    LiveExec --> LiveCheck{"Live result verified?"}
    LiveCheck -->|Failed| Rollback["Rollback on failure<br/>src/agentic/loop.py"]
    Rollback --> EndFailed["Run ends with failure recorded<br/>src/memory/memory.py"]
    LiveCheck -->|Passed| Learn["Learn DAG and memory<br/>src/agentic/dag_store.py and src/memory/memory.py"]
    Learn --> Done["Goal complete<br/>src/agentic/loop.py"]
```

## How it works

Aidon starts from a goal supplied by the user, rather than from a pre-written script. `main.py` and `runtime.py` assemble the model client, sandbox, approval gate, memory, and other collaborators, then hand the goal to `GoalRunner`. In Ask mode, `InterviewRunner` asks follow-up questions until a `Spec` can be verified; in Plan mode, which is the default, planning proceeds directly, and Execute mode runs straight through. Research uses `Researcher` to obtain facts with sources, while `Memory` recalls past episodes and knowledge from SQLite, FAISS, or Qdrant-backed stores.

The planner produces a DAG rather than a loose list, so dependencies and acceptance criteria are explicit. `DAG.validate()` and `verify_plan()` check the plan before execution. The sandbox phase runs commands and tools in an isolated workdir, verifies deliverables by code, and repairs only failed steps within a bounded attempt limit, looping back until steps pass or attempts are exhausted. Then `ApprovalGate` presents one decision card for consequential live actions, failing closed on timeout. Approved work executes live, is verified again, and rolls back on failure. Successful runs are learned through `DagStore` and `Memory`, allowing later goals to adapt a saved workflow instead of planning from scratch.