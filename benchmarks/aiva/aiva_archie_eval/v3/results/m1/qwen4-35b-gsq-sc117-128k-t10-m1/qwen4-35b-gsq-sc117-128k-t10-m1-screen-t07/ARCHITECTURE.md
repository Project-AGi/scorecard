# Architecture

Aidon's goal execution is a single pipeline that starts at a command-line entry point and ends in a run report. This document describes the pipeline as it exists in the pinned snapshot (commit `5ecbbdec`, 2026-11-04), using only the components and signatures present in `src/`.

## Diagram

```mermaid
flowchart TD
    U["User goal: chat, WhatsApp or Slack, or CLI"] --> M["src/system/main.py: main(argv)"]
    M --> CP["src/system/cli_parser.py: build_parser"]
    M --> CFG["src/system/config.py: Config.load(home)"]
    CFG --> RT["src/system/runtime.py: _run_sandbox, _run_workspace, _network_available, _make_memory, _make_governor, _make_web_researcher, _cli_gate"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox(workdir, backend, allow_network, require_isolation)"]
    RT --> MEM["src/memory/memory.py: Memory via _LazyMemory"]
    RT --> GOV["src/agentic/governor.py: Governor caps per conversation"]
    RT --> AGATE["src/interface/approval.py: ApprovalGate"]
    MEM --> STORE["src/memory/stores.py: make_store, SQLiteFaissStore, QdrantStore, SQLiteStore"]
    RT --> GR["src/agentic/loop.py: GoalRunner"]
    GR --> MC["src/system/model_client.py: ModelClient.chat_response"]
    GR --> MODE{"Mode selected: Plan, Ask or Execute"}
    MODE -->|"Ask"| IV["src/agentic/interview.py: InterviewRunner.start_from_message"]
    IV --> ATT{"Spec sheet attached?"}
    ATT -->|"yes"| LAS["InterviewRunner.load_attached_spec"]
    ATT -->|"no"| IVQ["Interview turns through ModelClient.chat"]
    LAS --> SPEC["src/agentic/spec.py: Spec.verify, parse_spec_sheet"]
    IVQ --> SPEC
    SPEC --> RUN["GoalRunner.run(goal, spec, research_report, live_actions)"]
    MODE -->|"Plan default or Execute"| RUN
    RUN --> RECALL["Memory.recall_both and conversation_context"]
    RECALL --> PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    PLAN --> DAG["src/agentic/dag.py: DAG.validate_strict, topological_order, to_plan_steps"]
    DAG --> DQ{"DAG valid?"}
    DQ -->|"no"| REPLAN["PlanningMixin replan within MAX_PLAN_REPAIRS"]
    REPLAN --> PLAN
    DQ -->|"yes"| RSQ{"Research needed?"}
    RSQ -->|"yes"| RES["src/agentic/research.py: Researcher.research"]
    RES --> RRP["PlanningMixin._research_and_replan"]
    RRP --> DAG
    RSQ -->|"no"| EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    EXEC --> RESQ{"Checkpoints present for resume?"}
    RESQ -->|"yes"| DXR["src/agentic/dag_executor.py: DAGExecutor.resume"]
    RESQ -->|"no"| DXE["src/agentic/dag_executor.py: DAGExecutor.execute or execute_parallel"]
    DXR --> STEP["src/capabilities/tools.py: ToolRegistry.call"]
    DXE --> STEP
    STEP --> SBRUN["Sandbox.run(command, env, input_text)"]
    STEP --> PLUGQ{"Step needs a plugin tool or skill?"}
    PLUGQ -->|"yes"| PF["src/capabilities/plugins.py: preflight_plugin(source_dir)"]
    PF --> ASKAP["plugins.ask_plugin_approval(gate, approve, preflight, context)"]
    ASKAP --> APQ{"Human approved adoption?"}
    APQ -->|"yes"| COMMIT["plugins.commit_plugin then PluginRegistry.call"]
    APQ -->|"no"| STEP
    COMMIT --> STEP
    PLUGQ -->|"no"| STEP
    SBRUN --> VER["src/agentic/verify.py: verify_plan(workdir, deliverables, criteria)"]
    VER --> VQ{"All criteria met?"}
    VQ -->|"no"| ATQ{"Attempts below MAX_ATTEMPTS?"}
    ATQ -->|"yes"| FIX["Repair only failed steps"]
    FIX --> STEP
    ATQ -->|"no"| GATE["ApprovalGate.ask(kind, title, body)"]
    VQ -->|"yes"| GATE
    GATE --> DEC{"Decision"}
    DEC -->|"timeout, fail closed"| FIN["RunFinalizationMixin builds RunReport"]
    DEC -->|"reject"| FIN
    DEC -->|"approve"| LIVE["execution_backend live actions for approved steps only"]
    LIVE --> LIVEV["verify_plan over live deliverables"]
    LIVEV --> FIN
    FIN --> RS["format_run_stats returned to main"]
    RS --> M
    FIN --> LEARN["Learning phase"]
    LEARN --> MEMREC["Memory.record_episodic and promote_to_ltm"]
    LEARN --> DAGLEARN["src/agentic/dag_store.py: DagStore.learn and save"]
    LEARN --> SKILL["src/capabilities/skill_lifecycle.py: LifecycleStore.record_success or record_failure"]
    MEMREC --> MEM
    DAGLEARN --> ADAPT["src/agentic/adapt.py: adapt_experience for a similar new goal"]
    ADAPT --> DAG
```

## How it works

Execution begins in `src/system/main.py`, which parses arguments with `cli_parser.build_parser`, loads `Config` from the environment and `.env`, and then uses the helpers in `src/system/runtime.py` to build the run's collaborators: a `Sandbox`, a lazily constructed `Memory`, a `Governor` for per-conversation call and token caps, an `ApprovalGate`, and a web researcher. The `GoalRunner` in `src/agentic/loop.py` receives all of these plus a `ModelClient` and a `PluginRegistry`, and its `run(goal, spec, research_report, live_actions)` is the single entry into goal execution.

Before any planning, the runner selects a mode. Plan mode is the default and goes straight to `GoalRunner.run`. Ask mode routes through `InterviewRunner.start_from_message`, which either performs interview turns through `ModelClient.chat` or loads an attached sheet with `load_attached_spec`; both paths converge on `Spec.verify` and `parse_spec_sheet` in `src/agentic/spec.py`, producing the verified spec that is passed into `run`.

Inside the run, recall comes first: `Memory.recall_both` and `conversation_context` supply prior episodes and knowledge over the SQLite+FAISS or Qdrant store built by `stores.make_store`. `PlanningMixin._plan` then turns the goal and spec into a DAG, which `dag.py` validates with `validate_strict`, orders with `topological_order`, and flattens with `to_plan_steps`. An invalid DAG replans within `MAX_PLAN_REPAIRS`. When research is needed, `Researcher.research` fetches sources and `_research_and_replan` feeds the result back into DAG construction.

`PlanRunMixin._execute_plan` drives execution. If checkpoints exist, `DAGExecutor.resume` picks up partial results; otherwise `execute` or `execute_parallel` runs the topological order. Each step goes through `ToolRegistry.call`, which runs commands in `Sandbox.run` with the configured backend and resource limits, or dispatches to a plugin after `preflight_plugin` and `ask_plugin_approval` have been approved by the human gate. `verify.verify_plan` checks deliverables by code against the plan's criteria; failures repair only the failed steps until `MAX_ATTEMPTS` is exhausted.

Verification outcome decides what happens next. Either way the run reaches `ApprovalGate.ask`, which presents one decision card before live action and fails closed on timeout. Rejection or timeout finalizes the run; approval executes only the approved steps through the `execution_backend`, and the live deliverables are verified again. `RunFinalizationMixin` then builds a `RunReport`, which `format_run_stats` returns to `main`.

The learning phase persists what happened: `Memory.record_episodic` and `promote_to_ltm` keep episodic knowledge, `DagStore.learn` and `save` store the successful DAG for later recall, and `LifecycleStore.record_success` or `record_failure` updates skill state. A recalled DAG handed to `adapt.adapt_experience` is adapted to a similar new goal and re-enters the DAG validation cycle, closing the loop for the next goal.