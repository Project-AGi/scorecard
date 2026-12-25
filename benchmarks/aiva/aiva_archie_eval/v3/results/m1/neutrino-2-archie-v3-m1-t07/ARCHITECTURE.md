# Architecture

## Diagram

```mermaid
flowchart TD
    Start([User goal — chat / WhatsApp / Slack / CLI]) --> Mode{[Mode choice]}
    Mode --> Ask{[Ask mode]}
    Ask --> Interview[InterviewRunner — guided interview]
    Interview --> Spec[Spec — verified spec]
    Spec --> Plan_Start
    Mode --> Plan_Start
    Plan_Start[Planner — steps, deliverables, criteria, DAG] --> Research{[Research / recall]}
    Research --> Web[Web research — Researcher / deep researcher]
    Research --> Recall[Memory recall — episodes, knowledge, past DAGs]
    Web --> Replan[Replan with research context]
    Recall --> Replan
    Replan --> DAG[DAG — adaptive workflow]
    DAG --> Execute[DAGExecutor / plan execution — sandbox steps]
    Execute --> Verify{[Verify by code]}
    Verify --> Fail{[Failed step?]}
    Fail --> Repair[Repair failed step — max 3 attempts]
    Repair --> Execute
    Verify --> Approve{[Live action?]}
    Approve --> Gate[ApprovalGate — human decision card, fail-closed]
    Gate --> Rejected[Reject] --> End([Stop])
    Gate --> Live[Live execution — only approved actions]
    Live --> LiveVerify{[Verify live result]}
    LiveVerify --> Rollback[Rollback on failure] --> End
    LiveVerify --> Learn[Learn — persist DAG, skills, episodes]
    Learn --> Recall
    DAG --> Recall
    End([Goal complete])
```

## How it works

Aidon's goal-execution architecture is organized around a single orchestrating loop, `GoalRunner` in `src/agentic/loop.py`, which ties together planning, sandbox execution, verification, human approval, and learning. The CLI entry point (`src/system/main.py`) builds the runtime through `src/system/runtime.py`: it constructs the model client (`Message` / `ModelClient`), the `Sandbox`, the `ApprovalGate`, the `Memory` store (with `_LazyMemory` and `make_deep_researcher`, `_make_governor`, `_make_web_researcher`), and the `ToolRegistry`, then invokes the `GoalRunner`.

The flow begins with a plain-language goal. The user can start in Plan mode (default), in Ask mode (a guided interview), or in Execute mode. In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) conducts a chat-style interview and produces a verified `Spec` (`src/agentic/spec.py`), which can also be parsed from an attached spec sheet. The planner (`src/agentic/planning.py`, `PlanningMixin`, and `src/agentic/planner.py`) then constructs the workflow as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria (`src/agentic/dag.py`), rather than a loose list. Before finalizing, the agent researches and recalls: web search via `Researcher` (`src/agentic/research.py`) and the deep researcher, plus hybrid recall over past episodes and knowledge via `Memory` (`src/memory/memory.py`) and the DAG library (`src/agentic/dag_store.py`).

Execution runs in a sandbox (`src/capabilities/sandbox.py`) — Modal Sandbox, Docker, subprocess, or a VM over SSH — using sandbox tools dispatched by `ToolRegistry` (`src/capabilities/tools.py`). The DAG executor (`src/agentic/dag_executor.py`) supports parallel execution and crash-resume checkpoints, and `PlanRunMixin` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution. Verification is evidence-based: `verify.py` checks deliverables and criteria by code (including PDF/office extraction, budgets, exact content, and shopping-item criteria), and only failed steps are repaired (at most 3 attempts). An optional model second opinion exists but is off by default.

Every consequential action passes through the human via `ApprovalGate` (`src/interface/approval.py`) before going live: one decision card, fail-closed on timeout, with approvals also available on WhatsApp or Slack. Live execution (`src/capabilities/live.py`) runs only what was approved, verifies, and rolls back on failure. After success, the agent learns: the DAG is persisted in the DAG library, new skills go through the candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), episodes and knowledge are recorded in memory, and eligible successful workflows can later be recalled and adapted to similar goals (`src/agentic/adapt.py`, `src/agentic/learn_cycle.py`). The governor (`src/agentic/governor.py`) enforces file-based caps (calls, tokens, learns) and fails closed; the idle learn cycle consolidates the skill library.

The architecture keeps the heavy agentic reasoning on the Muse Spark model, with lightweight phases optionally routed to cheaper tiers (`src/agentic/clef_router.py`, `src/agentic/semantic_router.py`, `src/system/model_router.py`), while local conversation, memory, and sandbox options keep data on the owner's machine.