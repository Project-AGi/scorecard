# Architecture

## Diagram

```mermaid
flowchart TD
    A["main.py (entry point)"] --> B["GoalRunner.run(goal, spec, research_report, live_actions)"]
    B --> C{"Mode selection"}
    C -->|Ask| D["InterviewRunner.start_from_message"]
    C -->|Plan| E["PlanningMixin._plan"]
    C -->|Execute| E
    D --> F["Spec (verified spec sheet)"]
    F --> E
    E --> G["DAG (steps, deliverables, criteria)"]
    G --> H["DAGExecutor.execute"]
    H --> I["verify_plan / verify criteria"]
    I --> J{"Verify passed?"}
    J -->|no, attempts left| K["repair failed steps"]
    K --> H
    J -->|yes| L["ApprovalGate.ask"]
    L --> M{"Human approves?"}
    M -->|no / timeout| N["fail closed"]
    M -->|yes| O["Live execution"]
    O --> P["verify"]
    P --> Q["DagStore.learn / skill_lifecycle / learn_cycle"]
```

## How it works

Aidon turns a single natural-language goal into a verified, human-approved workflow. The entry point in `main.py` wires together a model client, a sandbox, an approval gate, memory, and a plugin registry, then hands control to `GoalRunner.run`. The runner first resolves the mode: in Ask mode an `InterviewRunner` chats with the user until a `Spec` is produced; in Plan or Execute mode planning proceeds directly. Either way, planning lives in `PlanningMixin._plan`, which turns the goal (plus any research and recalled experience) into a `DAG` of steps with deliverables and acceptance criteria.

Execution runs inside a `DAGExecutor`, which walks the graph and runs each step in a `Sandbox`. Every deliverable is checked by `verify_plan` and its criteria; failed steps are repaired, up to a bounded number of attempts, forming a repair loop back to the executor. Before anything goes live, an `ApprovalGate.ask` presents one decision card to the human and fails closed on timeout or rejection. Approved actions then execute for real, re-verify, and roll back on failure. Finally the `Learn` phase persists the DAG and skills so future similar goals can recall and adapt them.

The supporting seam keeps this safe: `Sandbox` isolates command execution, `ToolRegistry` is the only thing the loop calls directly, `PluginRegistry` adopts tools only after sandbox testing and human approval, and a `Governor` caps calls, tokens, and learns. Memory provides hybrid recall over episodes and knowledge, and `learn_cycle` performs idle self-improvement over the skill library.

---

The architecture is organized around a single goal-execution loop rather than a flat tool stack. `main.py` is the entry point; it constructs a `GoalRunner` (from `agentic/loop.py`) with a model client, a sandbox, an approval gate, memory, and a plugin registry, then calls `GoalRunner.run(goal, spec, research_report, live_actions)`.

**Mode selection.** The runner branches on mode. In Ask mode, `InterviewRunner.start_from_message` (from `agentic/interview.py`) interviews the user in chat until a verified `Spec` (from `agentic/spec.py`) is produced; that spec feeds planning. In Plan mode (the default) or Execute mode, planning proceeds directly.

**Planning.** `PlanningMixin._plan` (from `agentic/planning.py`) builds a `DAG` (from `agentic/dag.py`) of steps with deliverables and acceptance criteria. The DAG is adaptive: `adapt_dag`/`compose_dags` recall and adapt past workflows, and `_research_and_replan` can replan after research.

**Sandbox execution with repair.** A `DAGExecutor` (from `agentic/dag_executor.py`) executes the graph, running each step inside a `Sandbox` (from `capabilities/sandbox.py`). `verify_plan` (from `agentic/verify.py`) checks deliverables against criteria; failed steps are repaired, looping back to the executor up to a bounded number of attempts (the repair cycle).

**Approval.** Before any live action, `ApprovalGate.ask` (from `interface/approval.py`) presents one decision card to the human. This is a decision diamond: on reject or timeout the flow fails closed; on approve it proceeds.

**Live execution.** Approved actions execute for real, re-verify, and roll back on failure.

**Learn.** The DAG is persisted via `DagStore.learn` (from `agentic/dag_store.py`), new skills flow through `skill_lifecycle`, and `learn_cycle` (from `agentic/learn_cycle.py`) performs idle self-improvement.

Supporting seams: `ToolRegistry` (from `capabilities/tools.py`) is the only thing the loop calls directly; `PluginRegistry` (from `capabilities/plugins.py`) adopts tools only after sandbox testing and human approval; a `Governor` (from `agentic/governor.py`) caps calls, tokens, and learns; and `Memory` (from `memory/memory.py`) provides hybrid recall over episodes and knowledge.