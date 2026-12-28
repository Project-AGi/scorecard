# Architecture

## Diagram

```mermaid
flowchart TD
  U["User goal<br/>chat, WhatsApp, Slack, or CLI"] --> M["src/system/main.py<br/>CLI entry"]
  M --> R["src/system/runtime.py<br/>runtime construction"]
  R --> G["src/agentic/loop.py<br/>GoalRunner.run"]
  G --> MODE{"Mode?"}
  MODE -->|"Ask"| I["src/agentic/interview.py<br/>InterviewRunner"]
  I --> S["src/agentic/spec.py<br/>Spec.verify and spec sheet"]
  S --> G
  MODE -->|"Plan or Execute"| MEM["src/memory/memory.py<br/>recall and conversation context"]
  MODE -->|"Plan or Execute"| RES["src/agentic/research.py<br/>Researcher.research"]
  MEM --> PLAN["src/agentic/planning.py<br/>PlanningMixin._plan"]
  RES --> PLAN
  PLAN --> DAG["src/agentic/dag.py<br/>DAG construction and validation"]
  DAG --> EXEC["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan"]
  EXEC --> RUN["Sandbox and tools<br/>src/capabilities/sandbox.py and src/capabilities/tools.py"]
  RUN --> VER["src/agentic/verify.py<br/>verify_plan"]
  VER --> OK{"Verified?"}
  OK -->|"No"| REPAIR["src/agentic/planning.py<br/>failure context and replanning"]
  REPAIR --> EXEC
  OK -->|"Yes"| APPR["src/interface/approval.py<br/>ApprovalGate.ask"]
  APPR --> DEC{"Human decision?"}
  DEC -->|"Reject or timeout"| FIN["src/agentic/run_finalization.py<br/>run finalization"]
  DEC -->|"Approve"| LIVE["src/capabilities/live.py<br/>approved live execution"]
  LIVE --> LVER["src/agentic/verify.py<br/>live verification"]
  LVER --> LIVOK{"Live verified?"}
  LIVOK -->|"No"| ROLLBACK["Rollback on failure"]
  ROLLBACK --> FIN
  LIVOK -->|"Yes"| LEARN["Learning<br/>src/agentic/dag_store.py and src/capabilities/skill_lifecycle.py"]
  LEARN --> FIN
  LEARN -->|"Later similar goal"| ADAPT["src/agentic/dag.py and src/agentic/adapt.py<br/>saved DAG recall and adaptation"]
  ADAPT --> PLAN
```

## How it works

Aidon’s entry point, `src/system/main.py`, starts a run and uses `src/system/runtime.py` to construct the configuration, sandbox, approval gate, memory, and other runtime dependencies. The central coordinator is `GoalRunner` in `src/agentic/loop.py`. Its `run` method accepts the goal, an optional verified specification, research results, and live actions.

Plan mode is the default. Ask mode instead uses `InterviewRunner` to gather missing details, after which `src/agentic/spec.py` verifies the specification and produces a spec sheet. An attached spec sheet can also supply requirements, while Execute mode can proceed directly.

Before planning, Aidon can recall conversation context, past episodes, and knowledge through `src/memory/memory.py`, and obtain sourced information through `src/agentic/research.py`. `PlanningMixin._plan` in `src/agentic/planning.py` combines these inputs with the goal and specification. The resulting workflow is represented and validated as a DAG in `src/agentic/dag.py`, rather than treated as an unordered list.

`PlanRunMixin._execute_plan` coordinates execution. Commands run through `Sandbox.run`, with sandbox tools dispatched through `ToolRegistry.call`. `verify_plan` checks deliverables and acceptance criteria using evidence. Failed steps are repaired or replanned, with the README limiting repairs to at most three attempts; the diagram’s repair edge therefore loops back to execution.

Before live action, `ApprovalGate.ask` presents the human decision. Rejection or approval-gate timeout prevents the live action, consistent with the fail-closed behavior described in the README. Approved work runs live, is verified, and rolls back on failure. Successful workflows and new skills are then persisted through the DAG store and skill lifecycle, allowing later goals to recall and adapt saved workflows instead of planning from scratch.