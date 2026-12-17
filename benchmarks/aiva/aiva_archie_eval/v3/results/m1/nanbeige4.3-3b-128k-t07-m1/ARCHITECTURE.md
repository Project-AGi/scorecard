# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["src/system/main.py — User goal entry (CLI / WebUI)"] --> GoalRunner["src/agentic/loop.py — GoalRunner"]
    GoalRunner --> ModeDecision{"src/agentic/loop.py — Mode decision: Plan / Ask / Execute"}
    ModeDecision -->|Plan mode (default)| Plan["src/agentic/planning.py — Plan DAG: steps, deliverables, criteria"]
    ModeDecision -->|Ask mode| Interview["src/agentic/interview.py — Guided interview → Verified Spec"]
    Interview --> Plan
    Plan --> Recall["src/memory/memory.py — Recall / knowledge"]
    Recall --> Plan
    Plan --> Research["src/agentic/research.py — Research with source facts"]
    Research --> Plan
    Plan --> DAG["src/agentic/dag.py — Adaptive DAG"]
    DAG --> Execute["src/agentic/dag_executor.py — Execute DAG in Sandbox"]
    Execute --> Verify{"src/agentic/verify.py — Verify plan criteria"}
    Verify -->|Pass| Approve["src/interface/approval.py — ApprovalGate (human decision)"]
    Verify -->|Fail / repair| Repair["src/agentic/plan_run.py — Repair failed steps, ≤3 attempts"]
    Repair --> Plan
    Approve -->|Approved| Live["src/capabilities/sandbox.py — Live execution"]
    Live --> Finalize["src/agentic/run_finalization.py — Finalize run / rollback on failure"]
    Finalize --> Learn["src/agentic/learn_cycle.py — Persist DAG and new skills"]
    Learn --> Adapt["src/agentic/adapt.py — Adapt saved workflow to a new goal"]
    Adapt --> Plan
    DAG --> Execute
```

## How it works

Aidon’s goal-execution architecture is organized around a single accountable loop: the user supplies a natural-language goal through the CLI or WebUI entry point (`src/system/main.py`), and the `GoalRunner` (`src/agentic/loop.py`) turns that request into a controlled, verifiable workflow. The first decision concerns execution mode. Plan mode is the default: the system constructs a plan and an adaptive DAG (`src/agentic/planning.py`, `src/agentic/dag.py`) that explicitly records steps, deliverables, dependencies, and acceptance criteria. If Ask mode is selected, the interview runner (`src/agentic/interview.py`) asks guided questions and produces a verified specification model (`src/agentic/spec.py`) before planning proceeds.

Before planning, Aidon performs research and recall. Research (`src/agentic/research.py`) obtains facts with source evidence, while memory (`src/memory/memory.py`) retrieves relevant prior episodes, knowledge, and experience, ensuring that plans are grounded in documented context rather than isolated model assertion. The resulting DAG is executed through the sandbox layer (`src/capabilities/sandbox.py`) and `DAGExecutor` (`src/agentic/dag_executor.py`), with crash-resume checkpoints so execution can recover safely. Verification is evidence-based (`src/agentic/verify.py`): it checks deliverables against explicit criteria, and only approved outcomes proceed. The human-in-the-loop gate (`src/interface/approval.py`) presents a decision card before any live action; approvals are fail-closed on timeout. If verification fails, the plan-run coordinator (`src/agentic/plan_run.py`) repairs only the failed steps, bounded by three attempts, and loops back to planning. Once live execution succeeds, run finalization handles verification and rollback, and the learn cycle (`src/agentic/learn_cycle.py`) persists the DAG and skill updates so subsequent similar goals can be adapted more efficiently through `src/agentic/adapt.py`. This architecture therefore balances autonomy with safety: every consequential action remains reviewable, reversible where possible, and continuously improved from completed runs.