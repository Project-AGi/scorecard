# Architecture

Aidon is an autonomous goal-execution agent that transforms a natural-language goal into a verified, approved, and persisted workflow. The system is built around a single orchestration class, `GoalRunner` (in `src/agentic/loop.py`), which composes several mixins—`PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, and `RunFinalizationMixin`—to drive the full lifecycle.

## Diagram

```mermaid
flowchart TD
    A["User Goal"] --> B["src/system/main.py"]
    B --> C["src/system/runtime.py"]
    C --> D{"Mode?"}
    D -->|"Ask"| E["src/agentic/interview.py"]
    E --> F["src/agentic/spec.py"]
    F --> G["src/agentic/research.py"]
    D -->|"Plan / Execute"| G
    G --> H["src/agentic/planning.py"]
    H --> I["src/agentic/dag.py"]
    I --> J["src/agentic/plan_run.py"]
    J --> K["src/agentic/dag_executor.py"]
    K --> L["src/capabilities/tools.py"]
    L --> M["src/capabilities/sandbox.py"]
    M --> N["src/agentic/verify.py"]
    N --> O{"Verified?"}
    O -->|"No — repair"| K
    O -->|"Yes"| P["src/interface/approval.py"]
    P --> Q{"Approved?"}
    Q -->|"Reject / Timeout"| R["Run halted"]
    Q -->|"Approve"| S["Live execution"]
    S --> T["src/agentic/dag_store.py"]
    T --> U["src/memory/memory.py"]
    U --> V["Run complete"]
    U --> W{"Similar goal?"}
    W -->|"Yes"| X["src/agentic/adapt.py"]
    X --> H
```

## How it works

A user submits a goal through the CLI (`src/system/main.py`) or the WebUI. `main.py` delegates to `src/system/runtime.py`, which constructs the runtime dependencies: a `Sandbox` instance, a `Memory` store, a `Governor` for budget enforcement, and an `ApprovalGate`. These are injected into `GoalRunner` (in `src/agentic/loop.py`), the central orchestrator.

**Mode selection.** `GoalRunner` accepts a `mode` parameter. In Ask mode, `src/agentic/interview.py` (`InterviewRunner`) conducts a guided conversation with the user to fill in missing details, producing a verified `Spec` (defined in `src/agentic/spec.py`). In Plan or Execute mode the goal proceeds directly.

**Research and recall.** Before planning, `src/agentic/research.py` (`Researcher`) performs web research to gather sourced facts. `src/agentic/planning.py` (`PlanningMixin`) also queries `src/memory/memory.py` via `_memory_context()` to recall relevant past experiences and knowledge, and `src/agentic/adapt.py` can adapt a previously saved DAG to the new goal, avoiding redundant planning.

**Plan construction.** `PlanningMixin._plan()` calls the model (through `src/system/model_client.py`) to produce a structured plan. The plan is represented as a `DAG` (in `src/agentic/dag.py`) of `DAGNode` objects with explicit dependencies, deliverables, and acceptance criteria. The DAG is validated (`validate()` / `validate_strict()`) and converted to topologically ordered steps.

**Sandbox execution.** `src/agentic/plan_run.py` (`PlanRunMixin._execute_plan()`) coordinates execution. It delegates to `src/agentic/dag_executor.py` (`DAGExecutor`), which walks the DAG in topological order (or in parallel via `execute_parallel()`), calling each node's tool through `src/capabilities/tools.py` (`ToolRegistry.call()`). Each tool call runs inside `src/capabilities/sandbox.py` (`Sandbox.run()`), which provides an isolated workdir with resource limits (CPU, memory, file-size, network).

**Verification and repair.** After execution, `src/agentic/verify.py` (`verify_plan()`) inspects the actual deliverables in the workdir and checks them against the plan's acceptance criteria using evidence-based checks (file content, currency totals, exact-content matching). If verification fails, the repair loop re-enters `DAGExecutor` for the failed steps, up to `MAX_ATTEMPTS` (3) and `MAX_PLAN_REPAIRS` retries.

**Human approval.** Before any consequential live action, `src/interface/approval.py` (`ApprovalGate.ask()`) presents a decision card to the user. The gate is fail-closed: if the user does not respond within the timeout, the decision defaults to rejection. The user can also approve or reject via WhatsApp or Slack.

**Live execution and learning.** Once approved, the plan's live actions are executed. On success, `src/agentic/dag_store.py` (`DagStore.learn()`) persists the DAG so it can be recalled for similar future goals. `src/memory/memory.py` records the episode (via `record_episodic()`) and any new knowledge. `src/agentic/learn_cycle.py` provides an idle self-improvement pass over the skill library. The `Governor` (`src/agentic/governor.py`) enforces per-conversation caps on model calls, tokens, and learning actions, failing closed when limits are exceeded.

**Recall and adaptation.** When a new goal arrives, `PlanningMixin._memory_context()` searches `Memory` for relevant past episodes. If a similar DAG is found, `src/agentic/adapt.py` (`adapt_experience()`, `adapt_dag()`) generalizes and re-instantiates it for the new goal, reducing planning cost. This closes the loop: successful runs become reusable templates, and the agent grows its own capability library over time.