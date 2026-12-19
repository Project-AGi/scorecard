# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal<br/>chat / CLI / messaging"]
    Main["src/system/main.py<br/>main()"]
    Runtime["src/system/runtime.py<br/>_make_governor / _make_memory / _cli_gate"]
    Mode{"Ask mode?"}
    Interview["src/agentic/interview.py<br/>InterviewRunner.start_from_message()"]
    SpecVerify{"src/agentic/spec.py<br/>Spec.verify()"}
    GoalRunner["src/agentic/loop.py<br/>GoalRunner.run()"]
    Governor{"src/agentic/governor.py<br/>Governor.check()"}
    Plan["src/agentic/planning.py<br/>PlanningMixin._plan()"]
    MemoryRecall["src/memory/memory.py<br/>Memory.recall()"]
    ResearchNeeded{"Research needed?"}
    Researcher["src/agentic/research.py<br/>Researcher.research()"]
    DAG["src/agentic/dag.py<br/>DAG.validate() / topological_order()"]
    ExecutePlan["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan()"]
    Sandbox["src/capabilities/sandbox.py<br/>Sandbox.run()"]
    VerifyPlan{"src/agentic/verify.py<br/>verify_plan()"}
    Repair["Repair failed steps only<br/>MAX_ATTEMPTS / MAX_PLAN_REPAIRS"]
    Approval{"src/interface/approval.py<br/>ApprovalGate.ask()"}
    Live["Live execution<br/>GoalRunner.run() live_actions"]
    LiveVerify{"Verify live result?"}
    Rollback["Rollback on failure"]
    Learn["src/agentic/dag_store.py<br/>DagStore.learn()<br/>src/memory/memory.py<br/>Memory.record()"]
    Done["Done"]
    Stopped["Stopped"]

    User --> Main
    Main --> Runtime
    Runtime --> Mode
    Mode -->|Yes| Interview
    Interview --> SpecVerify
    SpecVerify -->|Not verified| Interview
    SpecVerify -->|Verified| GoalRunner
    Mode -->|No - Plan mode default| GoalRunner
    GoalRunner --> Governor
    Governor -->|Budget exceeded| Stopped
    Governor -->|Within budget| Plan
    Plan --> MemoryRecall
    MemoryRecall --> ResearchNeeded
    ResearchNeeded -->|Yes| Researcher
    Researcher --> Plan
    ResearchNeeded -->|No| DAG
    Plan --> DAG
    DAG --> ExecutePlan
    ExecutePlan --> Sandbox
    Sandbox --> VerifyPlan
    VerifyPlan -->|Failed| Repair
    Repair --> ExecutePlan
    Repair --> Plan
    VerifyPlan -->|Passed| Approval
    Approval -->|Rejected or timeout| Stopped
    Approval -->|Approved| Live
    Live --> LiveVerify
    LiveVerify -->|Failed| Rollback
    Rollback --> Stopped
    LiveVerify -->|Passed| Learn
    Learn --> Done
```

## How it works

Aidon starts in `src/system/main.py`, which builds the runtime through `src/system/runtime.py`: a governor for call, token, and learning budgets, a memory store, an approval gate, and a sandbox. A goal may enter through the command line, WebUI, or messaging surfaces, but the execution core remains the same: `GoalRunner` in `src/agentic/loop.py`.

In Ask mode, `InterviewRunner` in `src/agentic/interview.py` turns conversation into a `Spec` in `src/agentic/spec.py`. Only after the spec verifies does planning proceed, so missing requirements are resolved before work is scheduled. Plan mode is the default path into the goal loop.

Planning uses `PlanningMixin._plan()` in `src/agentic/planning.py`, consulting `Memory.recall()` for prior episodes and knowledge, and `Researcher.research()` in `src/agentic/research.py` when sourced facts are needed. The result is represented as a DAG in `src/agentic/dag.py`, validated and ordered topologically, rather than as an unstructured list.

Execution is coordinated by `PlanRunMixin._execute_plan()` in `src/agentic/plan_run.py` through `Sandbox.run()` in `src/capabilities/sandbox.py`. `verify_plan()` in `src/agentic/verify.py` checks deliverables against criteria. Failed steps are repaired and re-executed, bounded by attempt limits, instead of restarting the whole goal.

Before any live action, `ApprovalGate.ask()` in `src/interface/approval.py` requires a human decision; rejection or timeout stops the run. Approved work proceeds, is verified again, and rolls back on failure. Successful runs are learned through `DagStore.learn()` and memory recording, allowing `src/agentic/adapt.py` to adapt a saved DAG to a similar future goal.