# Architecture

## Diagram

```mermaid
flowchart TD
  U["User goal: chat, WhatsApp, Slack, or CLI"] --> M["src/system/main.py: main(argv)"]
  M --> R["src/system/runtime.py: runtime construction helpers"]
  R --> G["src/agentic/loop.py: GoalRunner.run"]
  G --> D{"Mode or spec path?"}
  D -->|Ask| I["src/agentic/interview.py: InterviewRunner"]
  I --> S["src/agentic/spec.py: Spec.verify and spec sheet"]
  S --> P["src/agentic/planning.py: PlanningMixin._plan"]
  D -->|Plan or Execute| P
  G --> MEM["src/memory/memory.py: Memory.recall_both"]
  MEM --> ST["src/memory/stores.py: SQLite, FAISS, or Qdrant stores"]
  MEM --> P
  G --> RES["src/agentic/research.py: Researcher.research"]
  RES --> P
  P --> DAG["src/agentic/dag.py: DAG.validate and topological_order"]
  DAG --> PR["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
  PR --> SB["src/capabilities/sandbox.py: Sandbox.run"]
  PR --> TR["src/capabilities/tools.py: ToolRegistry.call"]
  SB --> VER["src/agentic/verify.py: verify_plan"]
  TR --> VER
  VER --> CHK{"Deliverables and criteria verified?"}
  CHK -->|No| PR
  CHK -->|Yes| AP{"Human approval?"}
  AP -->|Approve| LIVE["src/capabilities/execution.py: approved live execution"]
  LIVE --> DONE["src/agentic/run_types.py: RunReport"]
  AP -->|Reject or timeout| STOP["src/interface/approval.py: ApprovalGate fails closed"]
  DONE --> DS["src/agentic/dag_store.py: DagStore.learn"]
  DS --> AD["src/agentic/adapt.py: adapt_experience"]
  AD -->|Next similar goal| P
```

## How it works

Aidon enters through `src/system/main.py`, while `src/system/runtime.py` constructs the shared runtime pieces such as memory, research, sandbox, approval, and budget support. `GoalRunner.run` in `src/agentic/loop.py` coordinates the goal loop rather than treating planning as a loose list of tool calls.

The default Plan path can proceed directly, while Ask mode uses `InterviewRunner` to turn conversation into a specification. `Spec.verify` and the spec-sheet parser provide the verified requirements used for planning. Before planning, `Memory.recall_both` can recall episodic and knowledge material through the SQLite, FAISS, or Qdrant store adapters, and `Researcher.research` can supply sourced research. `PlanningMixin._plan` then constructs the workflow, with `DAG` providing validation, dependency ordering, and conversion to plan steps.

`PlanRunMixin._execute_plan` coordinates sandbox execution and direct sandbox-tool calls. `verify_plan` checks deliverables and acceptance criteria using evidence from the workdir. Failed steps are repaired within the bounded attempt limits, creating the repair loop back to plan execution. A successful sandbox result still does not authorize a live action: `ApprovalGate` requires a human decision and fails closed on timeout.

Approved live execution produces a `RunReport`. Eligible successful workflows are then saved through `DagStore.learn`; on a later similar goal, `adapt_experience` adapts the saved workflow instead of replaying it blindly, feeding the next planning cycle.