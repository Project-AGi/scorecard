# Architecture

Aidon's goal-execution path starts at `src/system/main.py`. `cli_parser.build_parser()` decides the surface: `cli_webui.run_webui()` for the browser, or a goal run. For a goal run, `src/system/runtime.py` assembles the pieces the runner needs — `Config.load()` from `src/system/config.py`, memory via `_make_memory()`, caps via `_make_governor()`, the sandbox via `_run_sandbox()`, network availability via `_network_available()`, and the approval gate via `_cli_gate()` — and hands them to `GoalRunner` in `src/agentic/loop.py`.

`GoalRunner` is a mixin composition: `PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `CapabilityInterviewMixin`, over shared types in `run_types.py` (`Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). All model turns go through `ModelClient.chat_response()` in `src/system/model_client.py`.

The mode decides how the goal becomes a `Spec`. Ask mode runs `InterviewRunner.start_from_message()` until `Spec.verify()` passes; an attached sheet enters through `load_attached_spec()`; Plan mode (the default) and Execute mode go straight to planning.

`PlanningMixin._plan()` recalls from `Memory` (backed by `make_store()` in `src/memory/stores.py`) and builds a `DAG` from `src/agentic/dag.py`, validated and topologically ordered into plan steps. `PlanRunMixin._execute_plan()` drives `DAGExecutor.execute()` node by node through `Sandbox.run()` and `ToolRegistry.call()`, then `verify_plan()` in `src/agentic/verify.py` checks deliverables by code. Failed steps are repaired and replanned, bounded by `MAX_PLAN_REPAIRS` and `MAX_ATTEMPTS`. `ApprovalGate.ask()` returns a `Decision` before anything live; approved steps run, are verified, and roll back on failure.

`RunFinalizationMixin` closes the loop: `DagStore.learn()` persists the DAG, `LifecycleStore.record_success()` advances skills, `Governor.record()` books the spend, and `Memory` stores the episode. The next similar goal is recalled and reshaped by `adapt_dag()` / `adapt_experience()` instead of replanned from scratch.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language"] --> MAIN["src/system/main.py — main()"]
    MAIN --> PARSER["src/system/cli_parser.py — build_parser()"]
    PARSER --> SURFACE{"Surface?"}
    SURFACE -->|"webui"| WEBUI["src/interface/cli_webui.py — run_webui()"]
    SURFACE -->|"goal"| RT["src/system/runtime.py — _make_memory(), _make_governor(), _run_sandbox(), _network_available(), _cli_gate()"]
    RT --> CFG["src/system/config.py — Config.load()"]
    RT --> GT["src/system/goal_tools.py — _goal_extra_tools()"]
    RT --> RUNNER["src/agentic/loop.py — GoalRunner"]
    RUNNER --> MC["src/system/model_client.py — ModelClient.chat_response()"]
    MC --> MCIMPL["HttpModelClient / NativeModelClient / MetaModelAPIClient"]
    RUNNER --> GOV["src/agentic/governor.py — Governor.check() and record()"]
    RUNNER --> MODE{"Mode?"}
    MODE -->|"Ask"| IV["src/agentic/interview.py — InterviewRunner.start_from_message()"]
    MODE -->|"attached spec sheet"| LSPEC["src/agentic/interview.py — load_attached_spec()"]
    MODE -->|"Plan default or Execute"| RUN["GoalRunner.run(goal, spec, research_report, live_actions)"]
    IV --> SPEC["src/agentic/spec.py — Spec.verify()"]
    LSPEC --> SPEC
    SPEC --> SPOK{"Spec verified?"}
    SPOK -->|"no — ask again"| IV
    SPOK -->|"yes"| RUN
    RUN --> PLAN["src/agentic/planning.py — PlanningMixin._plan()"]
    PLAN --> RECALL["src/agentic/planning.py — PlanningMixin._memory_context()"]
    RECALL --> MEM["src/memory/memory.py — Memory.recall_both()"]
    MEM --> STORES["src/memory/stores.py — make_store()"]
    STORES --> SQLF["SQLiteFaissStore / SQLiteStore"]
    STORES --> QDR["QdrantStore"]
    PLAN --> DAG["src/agentic/dag.py — DAG.validate(), topological_order(), to_plan_steps()"]
    DAG --> PRUN["src/agentic/plan_run.py — PlanRunMixin._execute_plan()"]
    PRUN --> RRP["src/agentic/planning.py — PlanningMixin._research_and_replan()"]
    RRP --> RSRC{"Facts sourced?"}
    RSRC -->|"no"| RES["src/agentic/research.py — Researcher.research() → ResearchReport"]
    RES -->|"replan, bounded by MAX_REPLANS"| PLAN
    RSRC -->|"yes"| EXEC
    PRUN --> EXEC{"DAGExecutor.execute() — node ready?"}
    EXEC -->|"yes"| ROUTE["src/agentic/dag.py — route_executor()"]
    ROUTE --> SBX["src/capabilities/sandbox.py — Sandbox.run()"]
    ROUTE --> TOOLS["src/capabilities/tools.py — ToolRegistry.call()"]
    TOOLS --> PLUG["src/capabilities/plugins.py — PluginRegistry.call()"]
    PLUG --> SCAN["src/capabilities/plugin_scan.py — scan_plugin()"]
    PLUG --> ADOPT["src/capabilities/plugins.py — preflight_plugin(), ask_plugin_approval(), commit_plugin()"]
    ADOPT --> LIFE["src/capabilities/skill_lifecycle.py — LifecycleStore"]
    SBX --> NEXT{"More nodes?"}
    PLUG --> NEXT
    NEXT -->|"yes"| EXEC
    NEXT -->|"no"| VERIFY["src/agentic/verify.py — verify_plan()"]
    VERIFY --> VOK{"All criteria met?"}
    VOK -->|"no — repair failed steps"| PLAN
    VOK -->|"yes"| GATE["src/interface/approval.py — ApprovalGate.ask()"]
    GATE --> DEC{"Decision?"}
    DEC -->|"reject or timeout, fail closed"| REPORT["src/agentic/run_types.py — RunReport"]
    DEC -->|"approve"| LIVE["Live execution of approved steps only"]
    LIVE --> LVER{"Verified?"}
    LVER -->|"no"| ROLL["Rollback and re-verify, bounded by MAX_ATTEMPTS"]
    ROLL --> LIVE
    LVER -->|"yes"| FIN["src/agentic/run_finalization.py — RunFinalizationMixin"]
    FIN --> DAGSTORE["src/agentic/dag_store.py — DagStore.learn()"]
    FIN --> LIFE
    FIN --> GOV
    DAGSTORE --> MEM
    MEM --> ADAPT["src/agentic/adapt.py — adapt_experience()"]
    ADAPT --> ADAG["src/agentic/dag.py — adapt_dag()"]
    ADAG --> PLAN
```

## How it works

**Entry and wiring.** `main()` parses argv and either starts the WebUI or runs a goal. The goal path is deliberately thin: `runtime.py` builds the collaborators (config, memory, governor, sandbox, gate, researcher) and `GoalRunner` receives them as constructor arguments. Nothing in the loop constructs its own dependencies, which is why the same runner can be driven from the CLI, the WebUI, messaging, or a scheduled trigger.

**Mode to spec.** The mode question is answered before any planning happens. Ask mode loops `InterviewRunner` against `Spec.verify()` until the spec is complete, so a vague goal becomes a checked artifact; an attached spec sheet skips the interview through `load_attached_spec()`. Plan mode and Execute mode pass the goal straight to `GoalRunner.run()`.

**Recall, research, plan.** `_plan()` first pulls context from `Memory`, which resolves through `make_store()` to SQLite+FAISS, plain SQLite, or Qdrant. The plan is a `DAG`, not a list: `validate()`, `topological_order()`, and `to_plan_steps()` turn nodes into executable steps with dependencies and acceptance criteria. `_research_and_replan()` sits between planning and execution and can send the runner back to `_plan()` with sourced facts, bounded by `MAX_REPLANS`.

**Execute, verify, repair.** `_execute_plan()` walks the DAG through `DAGExecutor`, routing each node to `Sandbox.run()` or `ToolRegistry.call()`. Plugin tools resolve through `PluginRegistry`, whose adoption path (`scan_plugin()` → `preflight_plugin()` → `ask_plugin_approval()` → `commit_plugin()`) records lifecycle state in `LifecycleStore`. `verify_plan()` checks deliverables by code rather than by assertion; failures feed back into `_plan()` as `failure_context`, capped by `MAX_PLAN_REPAIRS` and `MAX_ATTEMPTS`.

**Approve and go live.** Only after verification does `ApprovalGate.ask()` produce a `Decision`. Rejection or timeout fails closed into a `RunReport`. Approval releases only the approved steps, which are verified again and rolled back on failure.

**Learn.** `RunFinalizationMixin` persists the DAG via `DagStore.learn()`, records skill outcomes, and books governor spend. Because the DAG lands back in `Memory`, the next similar goal is retrieved and reshaped by `adapt_experience()` and `adapt_dag()` rather than planned from zero — the loop that closes the cycle.