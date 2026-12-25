# Architecture

Aidon is an autonomous AI agent built around a goal-execution loop that turns a natural-language goal into a verified, delivered outcome. At its core is `GoalRunner` (`src/agentic/loop.py`), which orchestrates plan, sandbox-execute, verify, approve, learn phases. The agent never works in the open without isolation: it plans inside a sandbox, repairs failed steps by code, routes reasoning through Muse Spark Open, and puts every consequential action through a human approval gate.

The architecture separates concerns into four packages. `system/` bootstraps the runtime — config, model client, and `main.py`. `agentic/` holds the goal loop, planning, DAG, verification, research, and learning. `capabilities/` contains sandbox execution, the tool and plugin registries, and capability hubs. `interface/` covers the WebUI, messaging surfaces, approval gate, and run control. Memory (`memory/`) provides hybrid SQLite+FAISS and Qdrant stores with EmbeddingGemma 2 vectors.

## Diagram

```mermaid
flowchart TD
    A[User Goal\ninterface/messaging] --> G[GoalRunner.run\nsrc/agentic/loop.py]
    G --> M{Mode Selection\nsrc/system/main.py}
    M -->|Ask| I[InterviewRunner\nsrc/agentic/interview.py]
    M -->|Plan / Execute| P[PlanningMixin._plan\nsrc/agentic/planning.py]
    I --> S[Spec.verify\nsrc/agentic/spec.py]
    S --> P
    P --> R[Researcher.research\nsrc/agentic/research.py]
    R --> RC{Recall Memory?\nsrc/memory/memory.py}
    RC -->|yes| RM[Memory.recall_both\nsrc/memory/memory.py]
    RC -->|no| D[DAG\nsrc/agentic/dag.py]
    RM --> D
    P --> D
    D --> PE[PlanRunMixin._execute_plan\nsrc/agentic/plan_run.py]
    PE --> DE[DAGExecutor.execute\nsrc/agentic/dag_executor.py]
    DE --> SN[Sandbox.run\nsrc/capabilities/sandbox.py]
    SN --> TR[ToolRegistry.call\nsrc/capabilities/tools.py]
    TR --> V{Verify?\nsrc/agentic/verify.py\nverify_plan}
    V -->|fail| RP[Repair\nsrc/capabilities/repair.py]
    RP --> CK{Attempts >= 3?\nsrc/agentic/run_types.py}
    CK -->|no| DE
    CK -->|yes| AG[ApprovalGate.ask\nsrc/interface/approval.py]
    V -->|pass| AG
    AG --> AP{Decision:\napprove?}
    AP -->|reject/timeout| FC[Fail-Closed\nsrc/interface/approval.py]
    AP -->|approve| LE[Live Execution\nsrc/capabilities/execution.py]
    LE --> LV{Verify by Code?\nsrc/agentic/verify.py}
    LV -->|fail| RL[Rollback\nsrc/agentic/plan_run.py]
    LV -->|pass| LS[Learn\nsrc/agentic/learn_cycle.py]
    LS --> DS[DAGStore.learn\nsrc/agentic/dag_store.py]
    DS --> MR[Memory.record\nsrc/memory/memory.py]
    MR --> PN[PluginRegistry.adopt\nsrc/capabilities/plugins.py]
    PN --> END([Goal Complete])
    FC --> END2([End])
    RL --> END2
```

## How it works

The user's goal enters through an interface surface — WebUI, WhatsApp, Slack, or CLI — and lands on `GoalRunner.run()` in `loop.py`. Mode selection determines the path: Ask mode invokes `InterviewRunner` (`interview.py`) to interview the user until a verified `Spec` (`spec.py`) is produced; Plan mode (default) proceeds directly to planning.

`PlanningMixin._plan` (`planning.py`) builds a DAG (`dag.py`) of steps with deliverables and criteria. Before committing to the plan, `Researcher.research` (`research.py`) fetches facts from URLs with source attribution, and the agent recalls relevant past episodes and knowledge from the memory store (`memory.py`). The planner adapts prior experience via `adapt_dag` (`adapt.py`) when a similar past workflow exists in the DAG library.

Execution proceeds through `PlanRunMixin._execute_plan`, which hands the DAG to `DAGExecutor` (`dag_executor.py`). The executor runs step nodes in `Sandbox` (`sandbox.py`) — isolated via subprocess, Docker, Bubblewrap, or VM over SSH — using `ToolRegistry` (`tools.py`) for tool calls. Each failed step is repaired up to three attempts (`MAX_ATTEMPTS`/`MAX_PLAN_REPAIRS` in `run_types.py`), with `verify_plan` (`verify.py`) checking deliverables against acceptance criteria by code rather than model opinion.

Before any live (irreversible) action, `ApprovalGate.ask` (`approval.py`) presents a decision card to the human owner; it fails closed on timeout. Only approved steps run live, followed by code-based verification and rollback on failure. On success, `DAGStore.learn` (`dag_store.py`) persists the DAG and `Memory.record` stores the experience; `run_learn_cycle` (`learn_cycle.py`) runs idle self-improvement over the skill library. New tools/skills flow through the plugin adoption pipeline with sandbox testing, security scanning, and human approval before becoming trusted.