# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>chat / WhatsApp / Slack / CLI"]
    Main["src/system/main.py<br/>main()"]
    ModeDecision{"Mode?<br/>Plan / Ask / Execute"}
    Interview["src/agentic/interview.py<br/>InterviewRunner"]
    Spec["src/agentic/spec.py<br/>Spec.verify()"]
    GoalRunner["src/agentic/loop.py<br/>GoalRunner.run()"]
    MemoryRecall["src/memory/memory.py<br/>Memory.recall()"]
    Research["src/agentic/research.py<br/>Researcher.research()"]
    Planning["src/agentic/planning.py<br/>PlanningMixin._plan()"]
    PlanRun["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan()"]
    Sandbox["src/capabilities/sandbox.py<br/>Sandbox.run()"]
    Tools["src/capabilities/tools.py<br/>ToolRegistry.call()"]
    Verify["src/agentic/verify.py<br/>verify_plan()"]
    VerifyDecision{"Verify passed?"}
    Repair["Repair failed steps<br/>max attempts in run_types.py"}
    Approval["src/interface/approval.py<br/>ApprovalGate.ask()"]
    ApprovalDecision{"Approved?"}
    Live["Live execution<br/>approved actions only"}
    Learn["src/agentic/dag_store.py<br/>DagStore.learn()<br/>and Memory.record()"]
    NextGoal["Next similar goal<br/>recall and adapt"]

    UserGoal --> Main
    Main --> ModeDecision
    ModeDecision -->|Ask| Interview
    ModeDecision -->|Plan or Execute| GoalRunner
    Interview --> Spec
    Spec -->|verified spec| GoalRunner
    GoalRunner --> MemoryRecall
    MemoryRecall --> Planning
    GoalRunner --> Research
    Research --> Planning
    Planning --> PlanRun
    PlanRun --> Sandbox
    PlanRun --> Tools
    Sandbox --> Verify
    Tools --> Verify
    Verify --> VerifyDecision
    VerifyDecision -->|No| Repair
    Repair --> PlanRun
    VerifyDecision -->|Yes| Approval
    Approval --> ApprovalDecision
    ApprovalDecision -->|Yes| Live
    ApprovalDecision -->|No or timeout| UserGoal
    Live --> Learn
    Learn --> NextGoal
    NextGoal --> GoalRunner
```

## How it works

Aidon starts when a user gives a goal in natural language through chat, WhatsApp, Slack, or the command line. The entry point is `src/system/main.py`, whose `main()` constructs the runtime pieces and starts the goal loop. The default posture is Plan mode; Ask mode uses `InterviewRunner` in `src/agentic/interview.py` to interview the user and produce a verified `Spec` in `src/agentic/spec.py` before planning. Execute mode proceeds more directly through the same central runner.

The core of the system is `GoalRunner.run()` in `src/agentic/loop.py`. It coordinates the model client, sandbox, approval gate, memory, tools, and planning mixins. Before building a plan, `PlanningMixin` in `src/agentic/planning.py` can consult memory through `Memory.recall()` and gather sourced evidence through `Researcher.research()` in `src/agentic/research.py`. The resulting plan is expressed as steps with deliverables and acceptance criteria, represented in the DAG-oriented model rather than as an unstructured list.

Execution is deliberately sandboxed first. `PlanRunMixin._execute_plan()` in `src/agentic/plan_run.py` drives work through `Sandbox.run()` in `src/capabilities/sandbox.py` and `ToolRegistry.call()` in `src/capabilities/tools.py`. After execution, `verify_plan()` in `src/agentic/verify.py` checks deliverables against criteria by evidence. If verification fails, only failed steps are repaired, bounded by the attempt limits defined in `run_types.py`, and the flow returns for another attempt.

Only after sandbox verification does the human decision point occur. `ApprovalGate.ask()` in `src/interface/approval.py` presents a single decision card before live action; timeout fails closed. Approved work proceeds live, while unapproved work returns to the user. Successful runs are persisted through `DagStore.learn()` in `src/agentic/dag_store.py` and memory recording, so a later similar goal can recall and adapt a prior workflow instead of planning entirely from scratch.