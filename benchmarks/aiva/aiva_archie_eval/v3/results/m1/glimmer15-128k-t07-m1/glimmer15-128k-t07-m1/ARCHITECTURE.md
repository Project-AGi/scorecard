# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal: chat, WhatsApp, Slack, or CLI"]
    Main["src/system/main.py: main"]
    Runtime["src/system/runtime.py: runtime helpers"]
    GoalRunner["src/agentic/loop.py: GoalRunner.run"]
    ModelClient["src/system/model_client.py: ModelClient.chat"]
    ModeDecision{"Mode: Ask, Plan, or Execute?"}
    Interview["src/agentic/interview.py: InterviewRunner"]
    Spec["src/agentic/spec.py: Spec.verify"]
    Research["src/agentic/research.py: Researcher.research"]
    MemoryRecall["src/memory/memory.py: Memory.recall"]
    Planning["src/agentic/planning.py: PlanningMixin._plan"]
    DAG["src/agentic/dag.py: DAG"]
    PlanRun["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    Sandbox["src/capabilities/sandbox.py: Sandbox.run"]
    Verify["src/agentic/verify.py: verify_plan"]
    VerifiedDecision{"Verified?"}
    RepairDecision{"Attempts remaining?"}
    Approval["src/interface/approval.py: ApprovalGate.ask"]
    ApprovedDecision{"Approved?"}
    LiveTools["src/capabilities/tools.py: ToolRegistry.call"]
    Learn["src/agentic/dag_store.py: DagStore.learn"]
    Adapt["src/agentic/adapt.py: adapt_experience"]
    MemoryRecord["src/memory/memory.py: Memory.record"]
    Complete["Completion reported to user"]

    UserGoal --> Main
    Main --> Runtime
    Runtime --> GoalRunner
    GoalRunner --> ModelClient
    GoalRunner --> ModeDecision
    ModeDecision -->|Ask| Interview
    Interview --> Spec
    Spec -->|verified spec| Research
    ModeDecision -->|Plan or Execute| Research
    Research --> MemoryRecall
    MemoryRecall --> Planning
    Planning -->|research and replan| Research
    Planning --> DAG
    DAG --> PlanRun
    PlanRun --> Sandbox
    Sandbox --> Verify
    Verify --> VerifiedDecision
    VerifiedDecision -->|yes| Approval
    VerifiedDecision -->|no| RepairDecision
    RepairDecision -->|yes| Sandbox
    RepairDecision -->|no| GoalRunner
    Approval --> ApprovedDecision
    ApprovedDecision -->|yes| LiveTools
    ApprovedDecision -->|no| Complete
    LiveTools --> Learn
    Learn --> Adapt
    Learn --> MemoryRecord
    Adapt --> MemoryRecord
    MemoryRecord --> Complete
```

## How it works

Aidon starts at `src/system/main.py`, which uses helpers in `src/system/runtime.py` to construct the runtime pieces needed for a run, including memory and governor support. The central coordinator is `GoalRunner.run` in `src/agentic/loop.py`. It drives the goal through the same overall sequence regardless of entry surface: understand the goal, gather evidence, plan, execute in a sandbox, verify, obtain human approval before live action, and then persist what was learned.

In Ask mode, `InterviewRunner` in `src/agentic/interview.py` interviews the user and produces a specification that is checked by `Spec.verify` in `src/agentic/spec.py`. In Plan or Execute mode, the goal proceeds more directly. Research uses `Researcher.research` in `src/agentic/research.py` for sourced facts, while `Memory.recall` in `src/memory/memory.py` supplies relevant past episodes and knowledge. Planning in `src/agentic/planning.py` builds a DAG represented by `src/agentic/dag.py`, so dependencies, deliverables, and acceptance criteria are explicit rather than a loose list. If research changes the plan, planning can loop back through research and replanning.

Execution is coordinated by `PlanRunMixin._execute_plan` in `src/agentic/plan_run.py`. Work runs through `Sandbox.run` in `src/capabilities/sandbox.py`, then `verify_plan` in `src/agentic/verify.py` checks deliverables against criteria. Failed verification can loop back for another attempt, bounded by the run's attempt limits. Only after verification does `ApprovalGate.ask` in `src/interface/approval.py` present the decision for live action. Approved work then uses `ToolRegistry.call` in `src/capabilities/tools.py`; rejected work ends without live execution.

Finally, successful workflows are persisted through `DagStore.learn` in `src/agentic/dag_store.py` and `Memory.record` in `src/memory/memory.py`. `adapt_experience` in `src/agentic/adapt.py` can adapt a saved workflow to a similar new goal instead of planning from scratch. Model calls go through `ModelClient` in `src/system/model_client.py`, keeping the model interface separate from the goal loop, planning, verification, approval, and learning stages.