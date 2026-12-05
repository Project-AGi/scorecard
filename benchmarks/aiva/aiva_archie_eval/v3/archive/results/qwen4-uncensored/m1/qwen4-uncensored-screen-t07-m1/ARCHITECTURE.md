# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal — chat, WhatsApp/Slack, or CLI"] --> MAIN["src/system/main.py — main(), cli_parser.build_parser"]
    MAIN --> CFG["system/config.py — Config.load"]
    MAIN --> RT["system/runtime.py — _make_memory, _make_governor, _make_web_researcher, _run_sandbox, _cli_gate"]
    RT --> MC["system/model_client.py — ModelClient"]
    RT --> MEM0["memory/memory.py — Memory"]
    MAIN --> MODE{"Mode chosen"}

    MODE -->|Ask| INT["agentic/interview.py — InterviewRunner.start_from_message"]
    INT --> SPEC["agentic/spec.py — Spec.verify, spec_sheet"]
    MODE -->|attached spec sheet| ATT["agentic/spec.py — parse_spec_sheet, InterviewRunner.load_attached_spec"]
    MODE -->|Execute| RUN
    SPEC --> RUN
    ATT --> RUN

    RUN["agentic/loop.py — GoalRunner.run"] --> MC
    RUN --> MEMC["agentic/planning.py — PlanningMixin._memory_context"]
    MEMC --> MEM0
    RUN --> RECALL{"Saved workflow recalled?"}
    RECALL -->|yes| ADAPT["agentic/adapt.py — adapt_experience\nagentic/dag.py — adapt_dag, compose_dags"]
    RECALL -->|no| PLAN["agentic/planning.py — PlanningMixin._plan"]
    ADAPT --> PLAN

    PLAN --> MC
    PLAN --> RES{"Research needed?"}
    RES -->|yes| RESR["agentic/research.py — Researcher.research"]
    RESR --> REPLAN["agentic/planning.py — PlanningMixin._research_and_replan"]
    REPLAN --> PLAN
    RES -->|no| EXEC

    EXEC["agentic/plan_run.py — PlanRunMixin._execute_plan"] --> DAGX{"Plan is a DAG?"}
    DAGX -->|yes| EXECUTOR["agentic/dag_executor.py — DAGExecutor.execute / resume"]
    DAGX -->|no| DISPATCH["agentic/tool_dispatch.py — ToolDispatchMixin"]
    EXECUTOR --> TOOLS
    DISPATCH --> TOOLS
    TOOLS["capabilities/tools.py — ToolRegistry.call"] --> PLUG["capabilities/plugins.py — PluginRegistry.call, preflight_plugin, commit_plugin"]
    TOOLS --> SBX["capabilities/sandbox.py — Sandbox.run"]
    SBX --> VERIFY["agentic/verify.py — verify_plan"]
    PLUG --> SBX

    VERIFY --> PASS{"Criteria met?"}
    PASS -->|no| REP{"Attempts left — MAX_ATTEMPTS, MAX_PLAN_REPAIRS"}
    REP -->|yes| EXEC
    REP -->|no| GATE
    PASS -->|yes| GATE{"Live actions pending?"}

    GATE -->|yes| APG["interface/approval.py — ApprovalGate.ask"]
    APG --> DEC{"Decision"}
    DEC -->|approve| LIVE["Live execution of approved actions"]
    DEC -->|reject or timeout — fail closed| FINAL
    LIVE --> V2["agentic/verify.py — verify_plan"]
    V2 --> OK{"Verified?"}
    OK -->|no| RB["Rollback on failure"]
    RB --> FINAL
    OK -->|yes| FINAL

    FINAL["agentic/run_finalization.py — RunFinalizationMixin"] --> LEARN["agentic/dag_store.py — DagStore.learn\nmemory/memory.py — Memory.record"]
    FINAL --> SKILL["capabilities/skill_lifecycle.py — LifecycleStore.record_success"]
    FINAL --> GOV["agentic/governor.py — Governor.record"]
    LEARN --> REPORT["RunReport — run_types.format_run_stats, interface/result_delivery.py"]
    SKILL --> REPORT
    GOV --> REPORT
```

## How it works

A goal enters through `src/system/main.py`, which parses arguments with `cli_parser.build_parser` and loads `Config` from the environment and `.env`. `runtime.py` does the wiring: it builds the lazily-constructed `Memory`, the `Governor` budget watchdog, the web researcher, the sandbox, and the CLI approval gate, then hands all of it to a single `GoalRunner` in `agentic/loop.py`. `ModelClient` is the only model interface, so `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient` are interchangeable behind `chat`, `chat_stream`, and `chat_response`.

Mode selection happens first. Plan mode goes straight to planning; Ask mode routes into `InterviewRunner.start_from_message`, which asks questions in conversation until `Spec.verify` reports the spec complete and `spec_sheet` renders it; an attached spec sheet skips the interview via `parse_spec_sheet` and `load_attached_spec`.

`GoalRunner.run` then pulls context from memory through `PlanningMixin._memory_context`. When a similar saved workflow exists, `adapt_experience` and `DAG.adapt_dag` / `compose_dags` rewrite it for the new goal instead of replaying it; otherwise `PlanningMixin._plan` builds a fresh plan of steps, deliverables, and acceptance criteria. `_research_and_replan` loops back into `_plan` when `Researcher.research` returns sourced facts that change the plan.

Execution is coordinated by `PlanRunMixin._execute_plan`. A DAG-shaped plan runs under `DAGExecutor`, which checkpoints per node so a run can `resume`; step execution goes through `ToolDispatchMixin` into `ToolRegistry.call`, where plugin tools are preflighted and committed via `PluginRegistry` and everything else runs in `Sandbox.run`. `verify_plan` checks deliverables by code — reading files, extracting text, checking ledger and currency criteria — and failed steps are repaired within `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`, looping back to execution.

If live actions remain, `ApprovalGate.ask` produces a `Decision`; rejection or timeout fails closed. Approved actions execute, are verified again, and roll back on failure. `RunFinalizationMixin` then learns: `DagStore.learn` persists the DAG, `Memory.record` writes episodes and knowledge, `LifecycleStore.record_success` advances skill state, and `Governor.record` books the calls, tokens, and learns. The run closes with a `RunReport` formatted by `format_run_stats` and delivered through `interface/result_delivery.py`.