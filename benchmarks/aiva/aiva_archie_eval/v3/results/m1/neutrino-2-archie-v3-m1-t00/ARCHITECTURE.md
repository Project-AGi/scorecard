# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal (chat / WhatsApp / Slack / CLI)"] --> ModeChoice{"Mode?"}
    ModeChoice -->|Ask| Interview["InterviewRunner (interview.py)"]
    ModeChoice -->|Plan| Plan["PlanningMixin (planning.py)"]
    ModeChoice -->|Execute| Plan
    Interview --> Spec["Spec (spec.py)"]
    Spec --> Plan
    Plan --> DAG["DAG (dag.py)"]
    DAG --> DAGExecutor["DAGExecutor (dag_executor.py)"]
    DAGExecutor --> Sandbox["Sandbox (sandbox.py)"]
    Sandbox --> ToolRegistry["ToolRegistry (tools.py)"]
    ToolRegistry --> DAGExecutor
    DAGExecutor --> Verify["verify_plan (verify.py)"]
    Verify -->|fail| Repair["PlanRunMixin repair (plan_run.py)"]
    Repair -->|≤3 attempts| DAGExecutor
    Verify -->|pass| Approval["ApprovalGate (approval.py)"]
    Approval -->|approve| Live["Live execution (live.py)"]
    Approval -->|reject/timeout| Stop["Stop / fail-closed"]
    Live --> Verify2["Verify (verify.py)"]
    Verify2 -->|fail| Rollback["Rollback"]
    Rollback --> DAGExecutor
    Verify2 -->|pass| Learn["Learn cycle (learn_cycle.py)"]
    Learn --> Memory["Memory (memory.py)"]
    Learn --> DagStore["DagStore (dag_store.py)"]
    Memory --> Plan
    DagStore --> Adapt["adapt_dag (adapt.py)"]
    Adapt --> Plan
    Plan --> Research["Researcher (research.py)"]
    Research --> Plan
    Plan --> Governor["Governor (governor.py)"]
    Governor --> Plan
```

## How it works

Aidon is an autonomous agent that takes a plain-language goal and executes it through a loop of planning, sandboxed execution, verification, human approval, and learning. The entry point is `src/system/main.py`, which builds the CLI parser, loads `Config`, constructs the runtime (memory, governor, sandbox, researcher, gate), and hands off to `GoalRunner` from `src/agentic/loop.py`.

The flow begins with a mode choice: Plan mode is the default, Ask mode runs an `InterviewRunner` that turns chat answers into a verified `Spec` (via `spec.py`), and Execute mode skips straight to planning. The `Spec` is then used by `PlanningMixin` (`planning.py`) to construct a plan, which is represented as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria (`dag.py`). The DAG is validated (`validate`, `validate_strict`) and topologically ordered before execution.

Execution is delegated to `DAGExecutor` (`dag_executor.py`), which uses crash-resume checkpoints and can run parallel workers. Each node is executed through the `Sandbox` (`sandbox.py`), which runs commands in an isolated workdir with resource limits, and the `ToolRegistry` (`tools.py`), which is the only tool set the loop executes directly. The sandbox is the trust boundary: work runs there first, and only verified steps go live.

After execution, `verify_plan` (`verify.py`) checks evidence — deliverables, criteria, budgets, exact content — rather than assertions. If verification fails, `PlanRunMixin` (`plan_run.py`) repairs only the failed steps, at most 3 attempts. If verification passes, the action passes through the `ApprovalGate` (`approval.py`), which fails closed on timeout and can be answered by replying approve/reject on WhatsApp or Slack. Only approved actions go live; on failure, rollback is attempted.

On success, the workflow is persisted: the DAG is saved to the `DagStore` (`dag_store.py`), skills are recorded through the skill lifecycle (`skill_lifecycle.py`), and the `learn_cycle.py` idle self-improvement cycle runs over the skill library. Memory (`memory.py`) stores episodes, knowledge, and experience, and the `adapt.py` module adapts saved workflows to similar new goals instead of replaying them blindly. Research (`research.py`) provides facts with sources, and the `Researcher` fetches URLs and claims before planning. The `Governor` (`governor.py`) enforces file-based caps on calls, tokens, and learns, failing closed.

The architecture is layered: `system/` handles config, model client, and entry point; `agentic/` handles the goal loop, DAG, planning, verification, and learning; `capabilities/` handles sandbox, tools, plugins, and skills; `interface/` handles approval, messaging, and run control; `memory/` handles stores and embeddings; and `social/` handles publishing. The model client (`model_client.py`) provides one interface over any backend — FakeClient, HttpModelClient, NativeModelClient, or MetaModelAPIClient — so the agentic loop is model-agnostic.

## Diagram notes

The diagram shows the goal-execution flow from user goal to completion, including the Ask-mode interview branch, the plan/DAG/execute/verify/approve/live/learn loop, the repair cycle (≤3 attempts), the rollback path, and the recall/adapt loop back into planning. Decision diamonds mark mode choice, verification outcome, and approval outcome. The diagram is a simplified representation of the snapshot's signatures; it does not invent connections not present in the snapshot.