# Architecture

Aidon executes a goal by turning one plain-language sentence into a verified, approved, and remembered piece of work. The whole run is orchestrated by `GoalRunner` in `src/agentic/loop.py`, which is assembled from mixins — `PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `CapabilityInterviewMixin` — so the loop owns the run order while each mixin owns one phase of it.

Everything the loop needs is built before the first turn. `src/system/main.py` parses argv, loads `Config` from the environment and `.env`, and asks `src/system/runtime.py` for the collaborators: a `ModelClient` (HTTP, native, or Meta Model API), a `Memory` over SQLite+FAISS or Qdrant, a `Sandbox`, an `ApprovalGate`, a `Governor` for file-based caps, and a `Researcher`.

The mode decides the entry point. Ask mode runs `InterviewRunner` until `Spec.verify()` reports a complete specification; an attached spec sheet is parsed straight into a `Spec`; Plan mode is the default; Execute mode runs through. Research and hybrid memory recall then feed `PlanningMixin._plan`, which produces steps with deliverables and acceptance criteria, and `_research_and_replan` can send the plan back for another pass.

Execution is a DAG, not a list. `DAGExecutor` walks the topological order with crash-resume checkpoints, dispatching each node through `ToolRegistry.call` into `Sandbox.run`. `verify_plan` then checks the work by code — reading deliverables, checking criteria, currency totals — and only failed steps are repaired, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

Consequential work stops at `ApprovalGate.ask`, which fails closed on timeout. Approved actions run live, with rollback available when the plan is reversible. Finally `RunFinalizationMixin` persists the DAG through `DagStore`, records episodes in `Memory`, and moves skills along the candidate → validated → trusted lifecycle in `LifecycleStore`, so the next similar goal is recalled and adapted rather than planned from scratch.

## Diagram

```mermaid
flowchart TD
    U["User goal — chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py — main(argv)"]
    MAIN --> PARSER["src/system/cli_parser.py — build_parser"]
    MAIN --> CFG["src/system/config.py — Config.load"]
    MAIN --> RT["src/system/runtime.py — _make_memory, _run_sandbox, _cli_gate, _make_governor, _make_web_researcher"]
    CFG --> MC["src/system/model_client.py — ModelClient"]
    RT --> MEM["src/memory/memory.py — Memory"]
    MEM --> STORE["src/memory/stores.py — make_store: SQLiteFaissStore, QdrantStore, SQLiteStore"]
    RT --> SBX["src/capabilities/sandbox.py — Sandbox"]
    RT --> GATE["src/interface/approval.py — ApprovalGate"]
    RT --> GOV["src/agentic/governor.py — Governor"]
    RT --> RES["src/agentic/research.py — Researcher"]
    MAIN --> RUNNER["src/agentic/loop.py — GoalRunner"]
    MC --> RUNNER
    MEM --> RUNNER
    SBX --> RUNNER
    GATE --> RUNNER
    GOV --> RUNNER
    RES --> RUNNER

    RUNNER --> MODE{"Mode?"}
    MODE -->|"Ask"| IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| LOADSPEC["src/agentic/interview.py — load_attached_spec"]
    MODE -->|"Plan (default)"| PLAN
    MODE -->|"Execute"| EXEC

    IV --> SPEC["src/agentic/spec.py — Spec.verify"]
    LOADSPEC --> SPEC
    SPEC --> SPECOK{"Spec verified?"}
    SPECOK -->|"no — ask the next question"| IV
    SPECOK -->|"yes"| RES

    RES --> REPORT["src/agentic/research.py — ResearchReport"]
    MEM --> RECALL["Memory.recall_both / conversation_context"]
    REPORT --> PLAN["src/agentic/planning.py — PlanningMixin._plan"]
    RECALL --> PLAN
    EXP["src/memory/experience.py — past episodes"] --> ADAPT["src/agentic/dag.py — dag_from_experience / adapt_dag"]
    ADAPT --> ADAPT2["src/agentic/adapt.py — adapt_experience"]
    ADAPT2 --> DAG

    PLAN --> REPLAN["src/agentic/planning.py — _research_and_replan"]
    REPLAN -->|"replan, up to MAX_REPLANS"| PLAN
    REPLAN --> DAG["src/agentic/dag.py — DAG.validate / to_plan_steps"]

    DAG --> EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    EXEC --> DAGEX["src/agentic/dag_executor.py — DAGExecutor.execute / resume"]
    DAGEX --> TOOLS["src/capabilities/tools.py — ToolRegistry.call"]
    TOOLS --> SBX
    SBX --> VERIFY["src/agentic/verify.py — verify_plan / check_criterion"]
    VERIFY --> VOK{"Verified?"}
    VOK -->|"no — repair failed steps, under MAX_ATTEMPTS"| PLAN
    VOK -->|"yes"| ASK

    ASK["src/interface/approval.py — ApprovalGate.ask"] --> DEC{"Decision?"}
    DEC -->|"reject or timeout — fail closed"| FINAL
    DEC -->|"approve"| LIVE["Live execution — approved actions only, rollback if reversible"]
    LIVE --> FINAL["src/agentic/run_finalization.py — RunFinalizationMixin"]
    FINAL --> REPORTOUT["RunReport"]

    FINAL --> DAGSTORE["src/agentic/dag_store.py — DagStore.learn / save"]
    FINAL --> MEMREC["Memory.record_episodic / promote_to_ltm"]
    MEMREC --> EXP

    RUNNER --> ADOPT["src/capabilities/plugins.py — PluginRegistry.adopt"]
    ADOPT --> SCAN["src/capabilities/plugin_scan.py — scan_plugin / preflight_plugin"]
    SCAN --> TEST["src/capabilities/skill_test_backend.py — sandbox test"]
    TEST --> PADAPT["src/capabilities/plugins.py — ask_plugin_approval"]
    PADAPT --> COMMIT["src/capabilities/plugins.py — commit_plugin"]
    COMMIT --> LIFE["src/capabilities/skill_lifecycle.py — LifecycleStore.record_success"]
    LIFE -->|"trusted skill enters plan prompts"| PLAN
```

## How it works

**Startup.** `main(argv)` in `src/system/main.py` is the single entry point for the CLI, the WebUI, and messaging surfaces. It builds the argument parser, loads `Config`, and delegates construction to `src/system/runtime.py`, which returns the memory framework, the sandbox, the approval gate, the governor, and the researcher. `ModelClient` hides whether the model is reached over HTTP, a native endpoint, or the Meta Model API, so every phase of the loop talks to one interface.

**Mode and spec.** Ask mode hands the message to `InterviewRunner`, which asks questions in chat until `Spec.verify()` is satisfied and writes the spec sheet. An attached spec sheet skips the interview through `load_attached_spec`. Plan mode is the default and goes straight to planning; Execute mode runs through.

**Research, recall, and plan.** `Researcher` produces a `ResearchReport` of facts with sources rather than model assertions, and `Memory.recall_both` supplies hybrid recall over past episodes and knowledge. `DAG.adapt_dag` and `adapt_experience` reshape a recalled workflow to the new goal instead of replaying it. `PlanningMixin._plan` emits steps with deliverables and acceptance criteria, `_research_and_replan` can loop back for another pass, and `DAG.validate` plus `to_plan_steps` turn the graph into executable steps.

**Execute, verify, repair.** `PlanRunMixin._execute_plan` drives `DAGExecutor`, which walks the topological order with crash-resume checkpoints and dispatches nodes through `ToolRegistry.call` into `Sandbox.run`. `verify_plan` checks the result by code. Failures repair only the failed steps and loop back to planning under `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

**Approve and go live.** `ApprovalGate.ask` presents one decision card before any live action and fails closed on timeout. Approved actions execute live, with rollback when `plan_is_reversible` allows it.

**Learn.** `RunFinalizationMixin` saves the DAG through `DagStore`, records episodes in `Memory`, and promotes them to long-term memory. Tool and skill creation runs alongside: `PluginRegistry.adopt` preflights and scans a plugin, sandbox-tests it, asks for approval, and commits it, while `LifecycleStore` moves skills from candidate to validated to trusted so only trusted skills enter plan prompts.