# Architecture

Aidon is an autonomous AI agent that takes a single user goal and carries it through to a verified, human-approved completion — planning adaptively, executing in isolation, repairing failures, and learning from each run. At its heart sits `GoalRunner` in `src/agentic/loop.py`, which orchestrates a repeatable goal-execution loop. This document walks through that loop: the flow from goal to completion, the components involved, and how the system keeps autonomy bounded by human consent.

## Diagram

```mermaid
flowchart TD
    U(["User states goal"]) --> MAIN["src/system/main.py"]
    MAIN --> GR["src/agentic/loop.py — GoalRunner.run"]
    GR --> MODE{"Choice of mode?"}
    MODE -->|"Ask"| INT["src/agentic/interview.py — InterviewRunner"]
    INT --> SPEC["src/agentic/spec.py — Spec (verified sheet)"]
    SPEC --> GR
    MODE -->|"Plan"| RESRC["src/agentic/research.py — Researcher"]
    RESRC --> GR
    GR --> PLAN["src/agentic/planning.py — PlanningMixin._plan"]
    PLAN --> DAG["src/agentic/dag.py — DAG"]
    DAG --> VERIFY["src/agentic/verify.py — verify_plan"]
    VERIFY --> EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    EXEC --> DGEX["src/agentic/dag_executor.py — DAGExecutor.execute"]
    DGEX -->|"parallel workers"| SBX["src/capabilities/sandbox.py — Sandbox"]
    SBX --> TOOL["src/capabilities/tools.py — ToolRegistry.call"]
    TOOL --> RESULT{"Step OK?"}
    RESULT -->|"No — retry (≤3 attempts)"| REPAIR["src/capabilities/repair.py"]
    REPAIR --> DGEX
    RESULT -->|"Yes"| APPROVE["interface/approval.py — ApprovalGate.ask"]
    APPROVE --> DECIDE{"Approved?"}
    DECIDE -->|"No / timeout (fail closed)"| ROLLBACK["rollback on failure"]
    DECIDE -->|"Yes"| LIVE["live (approved) execution"]
    LIVE --> VERIFY2["verify results"]
    VERIFY2 --> STORE["src/agentic/dag_store.py — DagStore.save"]
    STORE --> LEARN["src/agentic/learn_cycle.py — run_learn_cycle"]
    LEARN --> SKILL["src/capabilities/skill_lifecycle.py — LifecycleStore"]
    SKILL -->|"trusted skill"| PLAN
    TOOL -.-> PLG["src/capabilities/plugins.py — PluginRegistry"]
    PLG --> SCAN["src/capabilities/plugin_scan.py — scan_plugin"]
    SCAN -->|"unsafe patterns blocked"| PGATE["src/capabilities/plugin_acceptance.py — adoption gate"]
    DGEX -->|checkpoint/resume| CKPT["src/agentic/dag_executor.py — checkpoint"]
```

## How it works

The user states a goal through the CLI or WebUI (`src/system/main.py`), which hands it to `GoalRunner.run` in `src/agentic/loop.py`. `GoalRunner` first chooses a mode. In the default **Plan** mode it proceeds directly to planning; in **Ask** mode it delegates to `InterviewRunner` in `src/agentic/interview.py`, which interviews the user in chat until a `Spec` (`src/agentic/spec.py`) is verified and attached. Either way, `GoalRunner._research_and_replan` in `src/agentic/planning.py` feeds a `Researcher` (`src/agentic/research.py`) that gathers facts with sources, then builds the plan as a **DAG** (`src/agentic/dag.py`) — steps carrying dependencies, deliverables, and acceptance criteria rather than a loose list.

The plan is checked by `verify_plan` in `src/agentic/verify.py`, which validates deliverables against code-based criteria. `PlanRunMixin._execute_plan` (`src/agentic/plan_run.py`) then hands the DAG to `DAGExecutor` (`src/agentic/dag_executor.py`), which runs ready nodes in parallel using sandbox workers. Each tool call goes through `ToolRegistry` (`src/capabilities/tools.py`) into a `Sandbox` (`src/capabilities/sandbox.py`) that isolates the work and applies resource limits. If a step fails, `src/capabilities/repair.py` retries it, looping back through `DAGExecutor` up to the configured cap (at most three attempts); checkpoints let a crashed run resume.

Before anything consequential goes live, `ApprovalGate.ask` (`interface/approval.py`) surfaces a single decision card to the human. It **fails closed on timeout**, and only the approved steps proceed to live execution, after which results are verified again with rollback on failure.

Finally, the system learns: `DagStore.save` (`src/agentic/dag_store.py`) persists the DAG, and `run_learn_cycle` (`src/agentic/learn_cycle.py`) runs the skill lifecycle — `candidate → validated → trusted` (`src/capabilities/skill_lifecycle.py`) — so trusted skills re-enter future plan prompts. Tool growth follows a parallel adopted path: `scan_plugin` (`src/capabilities/plugin_scan.py`) checks new plugins for unsafe patterns, an adoption gate requires human approval (`src/capabilities/plugin_acceptance.py`), and only adopted tools enter `PluginRegistry` (`src/capabilities/plugins.py`) for immediate and future use.