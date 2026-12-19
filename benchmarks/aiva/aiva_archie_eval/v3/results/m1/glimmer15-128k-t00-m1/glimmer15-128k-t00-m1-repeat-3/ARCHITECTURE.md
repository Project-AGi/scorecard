# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal"] --> Entry["Entry point: src/system/main.py"]
    Entry --> Runtime["Runtime setup: src/system/runtime.py"]
    Runtime --> Config["Config: src/system/config.py"]
    Runtime --> ModelClient["Model client: src/system/model_client.py"]
    Runtime --> Sandbox["Sandbox: src/capabilities/sandbox.py"]
    Runtime --> Memory["Memory: src/memory/memory.py"]
    Runtime --> ApprovalSetup["Approval gate setup: src/interface/approval.py"]
    Runtime --> Runner["GoalRunner: src/agentic/loop.py"]

    Runner --> ModeDecision{"Mode?"}
    ModeDecision -->|Ask mode| Interview["Interview: src/agentic/interview.py"]
    ModeDecision -->|Plan mode or Execute mode| ResearchPhase["Research and recall phase"]
    Interview --> SpecCheck{"Spec verified?"}
    SpecCheck -->|No| Interview
    SpecCheck -->|Yes| ResearchPhase

    ResearchPhase --> Research["Research: src/agentic/research.py"]
    ResearchPhase --> Recall["Recall: src/memory/memory.py"]
    Research --> Planning["Planning: src/agentic/planning.py"]
    Recall --> Planning

    Planning --> DagModel["DAG model: src/agentic/dag.py"]
    DagModel --> DagCheck{"Plan valid?"}
    DagCheck -->|No| Planning
    DagCheck -->|Yes| PlanRun["Plan execution: src/agentic/plan_run.py"]

    PlanRun --> DagExecutor["DAG executor: src/agentic/dag_executor.py"]
    DagExecutor --> SandboxExec["Sandbox execution: src/capabilities/sandbox.py"]
    SandboxExec --> Tools["Sandbox tools: src/capabilities/tools.py"]
    SandboxExec --> Verify["Verify: src/agentic/verify.py"]
    Verify --> VerifyCheck{"Verification passed?"}
    VerifyCheck -->|No, attempts remain| Repair["Repair failed steps in PlanRun"]
    Repair --> DagExecutor
    VerifyCheck -->|No, attempts exhausted| Finalize["Run finalization: src/agentic/run_finalization.py"]
    VerifyCheck -->|Yes| Approval["Approval: src/interface/approval.py"]
    Approval --> ApprovalCheck{"Approved?"}
    ApprovalCheck -->|No| Finalize
    ApprovalCheck -->|Yes| LiveExec["Live execution of approved actions"]
    LiveExec --> Finalize
    Finalize --> Learn["Learn and persist: src/agentic/dag_store.py and src/memory/memory.py"]
    Learn --> Done["Goal completed"]
```

## How it works

Aidon starts from a natural-language goal supplied through the entry point in `src/system/main.py`. Runtime construction in `src/system/runtime.py` assembles the configuration, model client, sandbox, memory, approval gate, and `GoalRunner` in `src/agentic/loop.py`. The model client provides one interface for chat and tool-capable calls, while the sandbox confines command execution to a workdir and the approval gate keeps live actions behind a human decision.

Before planning, Aidon may interview the user. `src/agentic/interview.py` turns conversation into a `Spec` defined in `src/agentic/spec.py`, looping until the specification is verified. In Plan mode, the runner then gathers evidence: `src/agentic/research.py` fetches sourced research and `src/memory/memory.py` recalls prior episodes and knowledge. `src/agentic/planning.py` uses that context to build a plan represented as a DAG in `src/agentic/dag.py`, with dependencies and acceptance criteria rather than a loose list.

Execution is coordinated by `src/agentic/plan_run.py` and `src/agentic/dag_executor.py`, which run nodes in dependency order and checkpoint progress for resume. Steps run first inside `src/capabilities/sandbox.py`, using sandbox tools from `src/capabilities/tools.py`, then `src/agentic/verify.py` checks deliverables against criteria by code. Only failed steps are repaired, with bounded attempts, looping back through execution and verification. After verification, `src/interface/approval.py` presents the decision for live actions; approval proceeds to live execution, rejection or timeout finalizes without it.

On completion, `src/agentic/dag_store.py` and memory persist successful workflows for later recall and adaptation. This closes the loop: a similar future goal can reuse a saved DAG instead of replanning from scratch.