# Architecture

Aidon turns one plain-language goal into a verified result by running a single, mostly linear pipeline with a few explicit loops and one hard human gate. The whole run is owned by `GoalRunner` in `src/agentic/loop.py`, which is assembled from mixins (`planning`, `plan_run`, `plan_execution`, `tool_dispatch`, `run_support`, `run_finalization`, `capability_interview`) and constructed by `src/system/main.py` using the wiring helpers in `src/system/runtime.py`.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language: chat, WhatsApp, Slack, or CLI"] --> M["src/system/main.py — main(argv)"]
    M --> CP["src/system/cli_parser.py — build_parser"]
    M -->|"no goal argument"| W["src/system/cli_webui.py — run_webui"]
    M -->|"goal argument"| CFG["src/system/config.py — Config.load"]
    GT["src/system/goal_tools.py — _goal_extra_tools"] --> RT
    CFG --> RT["src/system/runtime.py — _make_memory / _LazyMemory, _make_governor, _cli_gate / _scheduled_gate, _run_sandbox / _run_workspace, _make_web_researcher / make_deep_researcher, _network_available"]
    RT --> GR["src/agentic/loop.py — GoalRunner"]
    GR --> MODE{"mode: Plan, Ask, or Execute"}
    MODE -->|"Ask"| IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
    IV --> SPV["src/agentic/spec.py — Spec.verify"]
    SPV --> SPQ{"spec verified"}
    SPQ -->|"no, ask again"| IV
    SPQ -->|"yes"| SAVE["src/agentic/interview.py — _save_spec"]
    MODE -->|"attached spec sheet"| PARSE["src/agentic/spec.py — parse_spec_sheet"]
    PARSE --> SPV2{"Spec.verify passes"}
    SPV2 -->|"no"| IV
    SPV2 -->|"yes"| MEM
    MODE -->|"Plan or Execute"| MEM["src/memory/memory.py — Memory.recall_both and conversation_context"]
    SAVE --> MEM
    MEM --> STORE["src/memory/stores.py — make_store: SQLiteFaissStore, QdrantStore, SQLiteStore"]
    STORE --> SIM{"similar saved workflow"}
    SIM -->|"yes"| ADAPT["src/agentic/adapt.py — adapt_experience, src/agentic/dag.py — adapt_dag"]
    ADAPT --> PLAN["src/agentic/planning.py — PlanningMixin._plan"]
    SIM -->|"no"| PLAN
    PLAN --> RES["src/agentic/research.py — Researcher.research"]
    RES --> REPLAN["src/agentic/planning.py — _research_and_replan"]
    REPLAN --> RQ{"replan needed"}
    RQ -->|"yes, under MAX_REPLANS"| PLAN
    RQ -->|"no"| DAG["src/agentic/dag.py — DAG of nodes, dependencies, deliverables, acceptance criteria"]
    DAG --> DQ{"DAG.validate and validate_strict pass"}
    DQ -->|"no, under MAX_PLAN_REPAIRS"| PLAN
    DQ -->|"yes"| STEPS["src/agentic/dag.py — DAG.to_plan_steps"]
    STEPS --> GOV["src/agentic/governor.py — Governor.check"]
    GOV --> EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    EXEC --> DAGX["src/agentic/dag_executor.py — DAGExecutor.execute, execute_parallel, resume"]
    DAGX --> SBX["src/capabilities/sandbox.py — Sandbox.run"]
    SBX --> TOOL["src/capabilities/tools.py — ToolRegistry.call"]
    TOOL --> VERIFY["src/agentic/verify.py — verify_plan and check_criterion"]
    VERIFY --> CRIT{"all criteria pass"}
    CRIT -->|"no, failed steps only, under MAX_ATTEMPTS"| EXEC
    CRIT -->|"yes"| MV{"optional model verifier or critic requested"}
    MV -->|"yes"| VM["src/agentic/verifier_model.py and src/agentic/critic.py"]
    VM --> GAP
    MV -->|"no"| GAP{"capability gap during the run"}
    GAP -->|"yes"| PLUG["src/capabilities/plugins.py — preflight_plugin, scan_plugin, ask_plugin_approval, commit_plugin"]
    PLUG --> LIFE["src/capabilities/skill_lifecycle.py — LifecycleStore.record_success and record_failure"]
    LIFE --> EXEC
    GAP -->|"no"| GATE["src/interface/approval.py — ApprovalGate.ask"]
    GATE --> DEC{"Decision: approve or reject"}
    DEC -->|"reject or timeout, fail closed"| STOP["run stops, no live action"]
    DEC -->|"approve"| LIVE["Live execution of approved actions only, src/capabilities/execution.py"]
    LIVE --> LVERIFY["src/agentic/verify.py — verify_plan on live deliverables"]
    LVERIFY --> LQ{"live verification passes"}
    LQ -->|"no"| RB["rollback of unapproved or failed live changes"]
    RB --> STOP
    LQ -->|"yes"| LEARN["src/agentic/dag_store.py — DagStore.learn"]
    LEARN --> MEMW["src/memory/memory.py — Memory.record_episodic and promote_to_ltm"]
    MEMW --> REC["src/agentic/governor.py — Governor.record"]
    REC --> REP["src/agentic/run_types.py — RunReport"]
    REP --> FIN["src/agentic/run_finalization.py — RunFinalizationMixin"]
    FIN --> DONE["Goal complete"]
```

## How it works

Everything starts at `src/system/main.py`. `main(argv)` parses the command line with `cli_parser.build_parser`, loads `Config` from the environment and `.env`, and either hands off to `cli_webui.run_webui` when no goal was supplied or wires a run when one was. The wiring lives in `src/system/runtime.py`: `_run_sandbox` / `_run_workspace` build the `Sandbox`, `_make_memory` (or the lazy `_LazyMemory` wrapper) builds the memory stack, `_make_governor` builds the file-based cap tracker, `_cli_gate` / `_scheduled_gate` build the `ApprovalGate`, and `_make_web_researcher` / `make_deep_researcher` build the researcher. `goal_tools._goal_extra_tools` contributes the extra tool surface. All of it is passed into `GoalRunner`.

`GoalRunner.run` first resolves how the goal is specified. Plan mode is the default and goes straight to planning. Ask mode runs `InterviewRunner.start_from_message`, which asks questions until `Spec.verify` accepts the result, then `_save_spec` writes it; a failed verification simply loops back into the interview. An attached spec sheet is parsed by `spec.parse_spec_sheet` and verified the same way.

Before planning, the runner recalls context through `Memory.recall_both` and `conversation_context`, backed by whichever store `stores.make_store` selected (SQLite+FAISS, Qdrant, or plain SQLite). If a similar saved workflow exists, `adapt.adapt_experience` and `dag.adapt_dag` instantiate and edit the old DAG for the new goal instead of planning from scratch. Otherwise `PlanningMixin._plan` builds a fresh plan. The plan is then checked against real sources by `Researcher.research`, and `_research_and_replan` may send it back through `_plan` up to `MAX_REPLANS` times.

The plan is materialised as a `DAG` of nodes with dependencies, deliverables, and acceptance criteria, validated by `DAG.validate` / `validate_strict` and repaired through `_plan` up to `MAX_PLAN_REPAIRS`. `DAG.to_plan_steps` flattens it for `PlanRunMixin._execute_plan`, which runs steps through `DAGExecutor` (with checkpointed `resume` and `execute_parallel`) inside `Sandbox.run`, dispatching sandbox tools via `ToolRegistry.call`. `verify.verify_plan` and `check_criterion` judge each step by evidence in the workdir, not by the model's claim; only failed steps are retried, bounded by `MAX_ATTEMPTS`. An optional model verifier or critic can add a second opinion, off by default.

If the run needs a capability it does not have, the plugin path runs: `preflight_plugin`, `scan_plugin`, `ask_plugin_approval`, then `commit_plugin`, with outcomes recorded in `LifecycleStore`. Nothing consequential goes live without `ApprovalGate.ask` returning an approving `Decision`; the gate fails closed on timeout, and a rejected or timed-out decision ends the run with no live action. Approved work executes live, is verified again, and rolls back if verification fails. On success, `DagStore.learn` saves the workflow, `Memory.record_episodic` and `promote_to_ltm` persist the episode, `Governor.record` books the spend, and `RunReport` plus `RunFinalizationMixin` close the run — leaving a DAG that the next similar goal can recall and adapt.