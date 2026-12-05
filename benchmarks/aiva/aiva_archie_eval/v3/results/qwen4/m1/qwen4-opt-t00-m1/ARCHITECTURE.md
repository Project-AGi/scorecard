# Architecture

Aidon's goal execution is a single, mostly linear pipeline with three deliberate loops in it: an interview loop, a repair loop, and a cross-run learning loop. Everything is wired together in `src/system/main.py`, which parses arguments, loads `Config`, and asks `src/system/runtime.py` for the pieces a run needs — a `ModelClient`, a `Memory`, a `Governor`, a `Sandbox`, an `ApprovalGate`, and a web researcher. The run itself is `GoalRunner.run` in `src/agentic/loop.py`, which mixes in the phases: `PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, and `CapabilityInterviewMixin`.

The first branch is the mode. Plan mode goes straight to planning. Ask mode runs `InterviewRunner`, which asks questions in chat until `Spec.verify` is satisfied, or loads an attached spec sheet through `parse_spec_sheet`. Execute mode runs through with what it was given.

Before planning, `GoalRunner` recalls context from `Memory` (episodic plus knowledge, over the SQLite+FAISS / Qdrant / SQLite stores in `src/memory/stores.py`) and, when the goal needs outside facts, `Researcher.research` produces a `ResearchReport` of sourced claims rather than model assertions. `PlanningMixin._plan` then builds a `Plan` of `Step`s from `src/agentic/run_types.py`, expressed as a DAG (`src/agentic/dag.py`) with dependencies, deliverables, and acceptance criteria. Recalled workflows are not replayed blindly: `DAG.adapt_dag` and `adapt.adapt_experience` rewrite them for the new goal, and `DagStore` holds the saved library.

Execution goes through `PlanRunMixin._execute_plan` and `DAGExecutor`, which runs nodes in topological order (or in parallel) with crash-resume checkpoints. Sandbox tools are dispatched through `ToolRegistry.call` into `Sandbox.run` in an isolated workdir; adopted plugin tools go through `PluginRegistry.call`. `verify_plan` then checks deliverables by code — reading files, checking criteria, currency and content checks — and only failed steps are repaired, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

Nothing consequential goes live without `ApprovalGate.ask`, which fails closed on timeout. Live execution runs only the approved actions, verifies them, and rolls back on failure. Finally `RunFinalizationMixin` persists the outcome: the DAG into `DagStore.learn`, episodes and lessons into `Memory`, and skill state through `skill_lifecycle.LifecycleStore`. Those lessons come back into the next run's planning, which is the loop that makes repeated goals cheaper. `Governor.check` caps calls, tokens, and learns per conversation and fails closed.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language"]
    MAIN["src/system/main.py — main(argv)"]
    PARSER["src/system/cli_parser.py — build_parser"]
    WEBUI["src/interface/cli_webui.py — run_webui"]
    SURFACES["src/interface/webui.py and src/interface/messaging.py — chat, WhatsApp, Slack"]
    CFG["src/system/config.py — Config.load"]
    RT["src/system/runtime.py — _make_memory, _make_governor, _run_sandbox, _cli_gate, _make_web_researcher"]
    MODEL["src/system/model_client.py — HttpModelClient, NativeModelClient, MetaModelAPIClient"]
    GOALTOOLS["src/system/goal_tools.py — _goal_extra_tools"]
    MEM["src/memory/memory.py — Memory"]
    STORES["src/memory/stores.py — make_store: SQLite+FAISS, Qdrant, SQLite"]
    GOV["src/agentic/governor.py — Governor.check"]
    SBX["src/capabilities/sandbox.py — Sandbox"]
    GATE["src/interface/approval.py — ApprovalGate.ask"]
    RUNNER["src/agentic/loop.py — GoalRunner.run"]
    MODE{"mode: Plan, Ask, or Execute"}
    INT["src/agentic/interview.py — InterviewRunner.start_from_message"]
    SPEC["src/agentic/spec.py — Spec.verify, parse_spec_sheet"]
    SPECOK{"spec verified"}
    RECALL["Memory.recall_both — episodes and knowledge"]
    RES["src/agentic/research.py — Researcher.research"]
    REPORT["ResearchReport with sourced claims"]
    PLAN["src/agentic/planning.py — PlanningMixin._plan"]
    DAG["src/agentic/dag.py — DAG.to_plan_steps, DAG.validate"]
    ADAPT["src/agentic/adapt.py — adapt_experience"]
    DAGSTORE["src/agentic/dag_store.py — DagStore"]
    EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    DAGEX["src/agentic/dag_executor.py — DAGExecutor.execute, DAGExecutor.resume"]
    DISPATCH["src/agentic/tool_dispatch.py — ToolDispatchMixin"]
    TOOLS["src/capabilities/tools.py — ToolRegistry.call"]
    PLUGINS["src/capabilities/plugins.py — PluginRegistry.call"]
    SCAN["src/capabilities/plugin_scan.py — scan_plugin, adoption_gate"]
    RUN["Sandbox.run in an isolated workdir"]
    VERIFY["src/agentic/verify.py — verify_plan"]
    OK{"all criteria pass"}
    REPAIR{"attempts under MAX_ATTEMPTS and MAX_PLAN_REPAIRS"}
    REPLAN["PlanningMixin._research_and_replan"]
    APPROVE{"ApprovalGate.ask — Decision"}
    LIVE["execute only the approved live actions"]
    LIVEOK{"live verification passes"}
    ROLLBACK["rollback the live action"]
    WITHHELD["live action withheld — gate fails closed"]
    FINAL["src/agentic/run_finalization.py — RunFinalizationMixin"]
    LEARN["DagStore.learn, Memory.record_episodic, skill_lifecycle.LifecycleStore"]
    LESSONS["src/agentic/planning.py — PlanningMixin._failure_lessons_note"]
    OUT["RunReport and format_run_stats"]

    U --> MAIN
    MAIN --> PARSER
    MAIN --> WEBUI
    MAIN --> CFG
    MAIN --> RT
    MAIN --> GOALTOOLS
    MAIN --> RUNNER
    SURFACES --> RUNNER
    RT --> MEM
    RT --> GOV
    RT --> SBX
    RT --> GATE
    RT --> RES
    MEM --> STORES
    MODEL --> RUNNER
    GO