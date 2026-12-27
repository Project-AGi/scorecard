# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal — chat, WhatsApp, Slack, or CLI"]
    Main["src/system/main.py — main()"]
    Runtime["src/system/runtime.py — runtime construction"]
    GoalRunner["src/agentic/loop.py — GoalRunner.run"]
    ModeDecision{"Mode: Ask, Plan, or Execute?"}
    Interview["src/agentic/interview.py — InterviewRunner"]
    Spec["src/agentic/spec.py — Spec.verify"]
    MemoryRecall["src/memory/memory.py — Memory.recall"]
    Research["src/agentic/research.py — Researcher.research"]
    PluginRegistry["src/capabilities/plugins.py — PluginRegistry"]
    Plan["src/agentic/planning.py — PlanningMixin._plan"]
    DAG["src/agentic/dag.py — DAG and adapt_dag"]
    ReplanDecision{"Research and replan needed?"}
    PlanRun["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    Sandbox["src/capabilities/sandbox.py — Sandbox.run"]
    Tools["src/capabilities/tools.py — ToolRegistry.call"]
    Verify["src/agentic/verify.py — verify_plan"]
    VerifyDecision{"Sandbox verification passed?"}
    Approval["src/interface/approval.py — ApprovalGate.ask"]
    ApprovalDecision{"Approved?"}
    LiveActions["Approved live actions only"]
    LiveVerifyDecision{"Live verification passed?"}
    Rollback["Rollback on live failure"]
    Learn["src/agentic/dag_store.py — DagStore.learn"]
    MemoryRecord["src/memory/memory.py — Memory.record"]
    Complete["Completion — RunReport"]

    UserGoal --> Main
    Main --> Runtime
    Runtime --> GoalRunner
    GoalRunner --> ModeDecision
    ModeDecision -- Ask --> Interview
    Interview --> Spec
    Spec --> Research
    ModeDecision -- Plan or Execute --> Research
    GoalRunner --> MemoryRecall
    MemoryRecall --> Plan
    Research --> Plan
    PluginRegistry --> Plan
    Plan --> DAG
    DAG --> ReplanDecision
    ReplanDecision -- Yes --> Research
    Research --> Plan
    ReplanDecision -- No --> PlanRun
    PlanRun --> Sandbox
    Sandbox --> Tools
    Tools --> Verify
    Verify --> VerifyDecision
    VerifyDecision -- No, repair failed steps --> PlanRun
    VerifyDecision -- Yes --> Approval
    Approval --> ApprovalDecision
    ApprovalDecision -- No --> Plan
    ApprovalDecision -- Yes --> LiveActions
    LiveActions --> LiveVerifyDecision
    LiveVerifyDecision -- No --> Rollback
    Rollback --> PlanRun
    LiveVerifyDecision -- Yes --> Learn
    Learn --> MemoryRecord
    MemoryRecord --> Complete
    Learn --> Complete
```

## How it works

Aidon starts from a single goal given in plain language through chat, WhatsApp, Slack, or the command line. `src/system/main.py` is the entry point, and `src/system/runtime.py` constructs the runtime pieces used by a run, including the model client, sandbox, memory, researcher, and approval gate. The central coordinator is `GoalRunner.run` in `src/agentic/loop.py`.

The first branch is mode. Plan mode is the default, Execute mode runs straight through, and Ask mode uses `InterviewRunner` in `src/agentic/interview.py` to interview the user until the answers become a verified `Spec` in `src/agentic/spec.py`. Research and memory recall then inform planning: `Researcher.research` gathers sourced facts, and `Memory.recall` brings back relevant past episodes and knowledge. `PlanningMixin._plan` turns the goal, spec, research, and recalled context into a plan represented as a DAG in `src/agentic/dag.py`, with dependencies, deliverables, and acceptance criteria. If research and replanning are needed, the flow loops back through research and planning rather than proceeding blindly.

Execution is deliberately staged. `PlanRunMixin._execute_plan` runs the plan through `Sandbox.run` and the tools exposed by `ToolRegistry.call`, keeping work isolated before anything goes live. `verify_plan` checks deliverables against criteria using evidence rather than assertion. Failed verification repairs only the failed steps and loops back through execution, bounded by the attempt limits in the run types. Only after sandbox verification does `ApprovalGate.ask` present one human decision before live action; the gate fails closed on timeout, so an unanswered approval does not become an implicit yes.

Approved actions then execute live, with verification and rollback on failure. A successful run is learned through `DagStore.learn` and recorded in `Memory.record`, so a later similar goal can recall and adapt the saved DAG instead of planning from scratch.