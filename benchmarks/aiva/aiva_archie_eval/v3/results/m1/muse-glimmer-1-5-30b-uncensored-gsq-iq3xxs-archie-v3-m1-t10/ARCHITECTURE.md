# Architecture

Aidon is an autonomous AI agent for safe, verifiable goal execution. It accepts a goal in plain natural language through chat, WhatsApp, Slack, or the command line, then plans the work as a directed acyclic graph, tests it in a sandbox, verifies the result by code, and only sends approved work live. A human decision remains central: unproven work does not go live, and failure can trigger repair or rollback rather than silent acceptance.

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal<br/>chat / WhatsApp / Slack / CLI"]
    Main["src/system/main.py<br/>main()"]
    Runtime["src/system/runtime.py<br/>Config, memory, governor, sandbox, researcher"]
    GoalRunner["src/agentic/loop.py<br/>GoalRunner.run()"]
    PluginRegistry["src/capabilities/plugins.py<br/>PluginRegistry.load_all()"]
    ModeCheck{"Mode?<br/>Ask or Plan / Execute"}
    Interview["src/agentic/interview.py<br/>InterviewRunner"]
    SpecCheck{"Spec verified?<br/>src/agentic/spec.py<br/>Spec.verify()"}
    ResearchRecall["PlanningMixin._memory_context()<br/>Researcher.research()<br/>Memory.recall_both()"]
    PlanDAG["src/agentic/planning.py<br/>PlanningMixin._plan()<br/>src/agentic/dag.py DAG.validate()"]
    Adapt["src/agentic/adapt.py<br/>adapt_experience() / adapt_dag()"]
    PlanValid{"Plan valid?<br/>PlanRunMixin validation<br/>verify_plan()"}
    SandboxExec["src/capabilities/sandbox.py<br/>Sandbox.run()<br/>ToolRegistry.call()<br/>DAGExecutor.execute()"]
    SandboxVerify{"Verified?<br/>src/agentic/verify.py<br/>verify_plan()"}
    Repair["Repair only failed steps<br/>at most 3 attempts"]
    Approval["src/interface/approval.py<br/>ApprovalGate.ask()"]
    Approved{"Approved?<br/>fail-closed on timeout"}
    LiveExec["Live execution<br/>PlanRunMixin._execute_plan()<br/>approved actions only"]
    LiveVerify{"Live verified?<br/>verify_plan()"}
    Rollback["Rollback on failure"]
    Learn["src/agentic/dag_store.py<br/>DagStore.learn()<br/>Memory.record_episodic()<br/>LifecycleStore.record_success()"]
    Complete["Completed"]

    UserGoal --> Main
    Main --> Runtime
    Runtime --> GoalRunner
    GoalRunner --> PluginRegistry
    PluginRegistry --> ModeCheck
    ModeCheck -- Ask mode --> Interview
    ModeCheck -- Plan / Execute mode --> ResearchRecall
    Interview --> SpecCheck
    SpecCheck -- No --> Interview
    SpecCheck -- Yes --> ResearchRecall
    ResearchRecall --> Adapt
    Adapt --> PlanDAG
    PlanDAG --> PlanValid
    PlanValid -- No --> PlanDAG
    PlanValid -- Yes --> SandboxExec
    SandboxExec --> SandboxVerify
    SandboxVerify -- No --> Repair
    Repair --> SandboxExec
    SandboxVerify -- Yes --> Approval
    Approval --> Approved
    Approved -- No / timeout --> PlanDAG
    Approved -- Yes --> LiveExec
    LiveExec --> LiveVerify
    LiveVerify -- No --> Rollback
    LiveVerify -- Yes --> Learn
    Rollback --> Complete
    Learn --> Complete
```

## How it works

`src/system/main.py` is the entry point. It uses `Config` from `src/system/config.py` and helpers in `src/system/runtime.py` to construct memory, a governor, a sandbox, a researcher, and a `GoalRunner` from `src/agentic/loop.py`. The goal loop is the central coordinator: it receives the goal, optional spec, research report, and live actions, then moves through planning, sandbox execution, verification, approval, and learning.

In Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user in chat until a verified `Spec` is produced by `src/agentic/spec.py`. Plan mode is the default, and Execute mode runs more directly. Before planning, `PlanningMixin` gathers memory context, and `Researcher` in `src/agentic/research.py` supplies sourced facts rather than relying only on model assertions. Past successful workflows can be adapted with `adapt_experience` and `adapt_dag` instead of being replayed blindly.

Planning produces steps, deliverables, dependencies, and acceptance criteria as a DAG in `src/agentic/dag.py`. The DAG is validated, then executed through `PlanRunMixin`, `DAGExecutor`, `Sandbox.run`, and `ToolRegistry.call`. Verification uses `verify_plan` in `src/agentic/verify.py`, checking deliverables and criteria by code. Failed steps are repaired, at most three attempts, with the flow looping back to sandbox execution.

Only after sandbox verification does `ApprovalGate` in `src/interface/approval.py` ask the human. Approval is fail-closed on timeout, so unapproved work does not go live. Approved work is executed live, verified again, and rolled back on failure. Successful runs are learned through `DagStore.learn`, memory recording, and skill lifecycle state, so a similar future goal can recall and adapt the saved workflow instead of planning from scratch.