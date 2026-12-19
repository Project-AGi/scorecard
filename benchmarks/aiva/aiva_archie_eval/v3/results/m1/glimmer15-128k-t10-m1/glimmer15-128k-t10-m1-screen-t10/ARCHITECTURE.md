# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal<br/>src/system/main.py"]
    Runtime["Runtime construction<br/>src/system/runtime.py"]
    ModelClient["ModelClient<br/>src/system/model_client.py"]
    GoalRunner["GoalRunner.run()<br/>src/agentic/loop.py"]
    InterviewNeeded{"Interview needed?<br/>Ask mode or missing spec"}
    InterviewRunner["InterviewRunner<br/>src/agentic/interview.py"]
    Spec["Spec / verified spec<br/>src/agentic/spec.py"]
    SpecVerified{"Spec verified?<br/>Spec.verify()"}
    Research["Research and recall<br/>src/agentic/research.py<br/>src/memory/memory.py"]
    Plan["PlanningMixin._plan()<br/>src/agentic/planning.py"]
    DAG["DAG validation and ordering<br/>src/agentic/dag.py"]
    PlanRun["PlanRunMixin._execute_plan()<br/>src/agentic/plan_run.py"]
    Sandbox["Sandbox.run()<br/>src/capabilities/sandbox.py"]
    Verify{"Verify plan?<br/>src/agentic/verify.py"}
    Repair["Repair failed step only<br/>PlanRunMixin / PlanningMixin"]
    Approval["ApprovalGate.ask()<br/>src/interface/approval.py"]
    Approved{"Approved?<br/>fail-closed on timeout"}
    Live["Execute approved live actions<br/>GoalRunner.run()"]
    Finalize["RunFinalizationMixin<br/>src/agentic/run_finalization.py"]
    Learn["Learn: DagStore and Memory<br/>src/agentic/dag_store.py<br/>src/memory/memory.py"]
    Complete["Complete: RunReport<br/>src/agentic/loop.py"]

    User --> Runtime
    Runtime --> ModelClient
    ModelClient --> GoalRunner
    GoalRunner --> InterviewNeeded
    InterviewNeeded -->|Yes| InterviewRunner
    InterviewNeeded -->|No| Research
    InterviewRunner --> Spec
    Spec --> SpecVerified
    SpecVerified -->|No| InterviewRunner
    SpecVerified -->|Yes| Research
    Research --> Plan
    Plan --> DAG
    DAG --> PlanRun
    PlanRun --> Sandbox
    Sandbox --> Verify
    Verify -->|Failed, attempts remain| Repair
    Repair --> PlanRun
    Verify -->|Failed, attempts exhausted| Finalize
    Verify -->|Passed| Approval
    Approval --> Approved
    Approved -->|No or timeout| Finalize
    Approved -->|Yes| Live
    Live --> Finalize
    Finalize --> Learn
    Learn --> Complete
    Learn -.->|recall for a later goal| Research
```

## How it works

Aidon starts from a user goal supplied through `src/system/main.py`. Runtime construction in `src/system/runtime.py` assembles the components needed for a run, including a model client, sandbox, approval gate, memory, researcher, and governor helpers. `GoalRunner` in `src/agentic/loop.py` then coordinates the goal through planning, execution, verification, approval, and finalization.

When more information is needed, the interview path uses `InterviewRunner` in `src/agentic/interview.py` to turn conversation into a `Spec` in `src/agentic/spec.py`. The flow returns to the interview until the specification is verified. Research and recall then gather sourced evidence and prior context through `src/agentic/research.py` and `src/memory/memory.py` before planning.

Planning produces a structured plan, represented through the DAG utilities in `src/agentic/dag.py`, including validation and topological ordering. `PlanRunMixin` in `src/agentic/plan_run.py` executes the plan, with work run through `Sandbox` in `src/capabilities/sandbox.py`. Results are checked by `verify_plan` in `src/agentic/verify.py`; a failed step can be repaired and retried, up to the configured attempt limit, rather than restarting the whole plan unnecessarily.

Only after verification does the human decision point occur. `ApprovalGate` in `src/interface/approval.py` asks for approval before live actions, and timeout is treated as rejection. Approved work proceeds, then `RunFinalizationMixin` completes the run. Successful work can be learned through `DagStore` and memory so later goals can recall and adapt prior workflows instead of planning from scratch.