# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal in natural language"] --> Main["src/system/main.py main"]
    Main --> Runtime["src/system/runtime.py runtime construction"]
    Runtime --> GoalRunner["src/agentic/loop.py GoalRunner.run"]
    GoalRunner --> ModeCheck{"Mode: Plan, Ask, or Execute?"}
    ModeCheck -->|Ask| Interview["src/agentic/interview.py InterviewRunner"]
    Interview --> SpecCheck{"Spec verified? src/agentic/spec.py Spec.verify"}
    SpecCheck -->|No| Interview
    SpecCheck -->|Yes| ResearchRecall
    ModeCheck -->|Plan or Execute| ResearchRecall
    ResearchRecall["Research and recall: src/agentic/research.py Researcher.research and src/memory/memory.py Memory.recall"] --> Planning["src/agentic/planning.py PlanningMixin._plan"]
    Planning --> DagValidate{"DAG valid? src/agentic/dag.py DAG.validate"}
    DagValidate -->|No| Planning
    DagValidate -->|Yes| SandboxExec["Sandbox execution: src/capabilities/sandbox.py Sandbox.run and src/capabilities/tools.py ToolRegistry.call"]
    SandboxExec --> SandboxVerify{"Verified? src/agentic/verify.py verify_plan"}
    SandboxVerify -->|Failed step, at most 3 attempts| SandboxExec
    SandboxVerify -->|Passed| Approval["src/interface/approval.py ApprovalGate.ask"]
    Approval --> ApprovalCheck{"Approved? Fail-closed on timeout"}
    ApprovalCheck -->|Rejected or timeout| CompletionRejected["Run ends without live action"]
    ApprovalCheck -->|Approved| LiveExec["Live execution: src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    LiveExec --> LiveVerify{"Live verification passed?"}
    LiveVerify -->|No| Rollback["Rollback on failure"]
    Rollback --> LiveExec
    LiveVerify -->|Yes| Learn["Learn: src/agentic/dag_store.py DagStore.learn and src/memory/memory.py Memory.record"]
    Learn --> Completion["Goal completed"]
```

## How it works

Aidon starts from a single natural-language goal entered through the command line, WebUI, WhatsApp, Slack, or another supported interface. `src/system/main.py` is the entry point, and `src/system/runtime.py` prepares the shared pieces for a run, including memory, the web researcher, sandbox handling, and the approval gate. The central execution loop is `GoalRunner` in `src/agentic/loop.py`. It coordinates the model, sandbox, tools, verification, approval, and learning stages rather than letting any single component act independently.

The flow first selects a mode. Plan mode is the default, Ask mode runs a guided interview through `InterviewRunner`, which turns conversation answers into a verified `Spec`, and Execute mode proceeds without that interview step. Research and recall then gather evidence from web sources through `Researcher` and reuse relevant past episodes and knowledge through `Memory`. Planning converts the goal into a directed acyclic graph of steps, deliverables, dependencies, and acceptance criteria, validated by `DAG.validate`.

Execution happens first in an isolated sandbox using `Sandbox` and `ToolRegistry`. `verify_plan` checks deliverables against criteria by evidence. Only failed steps are repaired, with at most three attempts, looping back until the sandbox result passes. A consequential live action then passes through `ApprovalGate`, which fails closed on timeout. Only approved work proceeds to live execution in `PlanRunMixin._execute_plan`; if live verification fails, the flow rolls back and retries. On success, `DagStore.learn` and `Memory.record` persist the workflow and new knowledge, so a similar goal can recall and adapt a previous DAG instead of planning from scratch.