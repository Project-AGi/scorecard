ARCHITECTURE.md

# Architecture

Aidon executes a single user goal end to end: it turns plain language into a verified specification, recalls and adapts anything it already knows about similar goals, builds a DAG plan, runs it inside an isolated sandbox under a human approval gate, verifies the result with code, and persists what it learned. This document describes the goal-execution path only, using the components present in the pinned snapshot (commit `5ecbbdec`).

## Diagram

```mermaid
flowchart TD
    U["User goal - chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    CFG --> MC["src/system/model_client.py - MetaModelAPIClient.client_for_config"]
    MAIN --> RT["src/system/runtime.py - _make_memory, _make_governor, _cli_gate, _make_web_researcher, _network_available"]
    RT --> MEM["src/memory/memory.py - Memory"]
    MEM --> STORE["src/memory/stores.py - SQLiteFaissStore, QdrantStore, SQLiteStore"]
    RT --> GOV["src/agentic/governor.py - Governor.check"]
    RT --> GATE["src/interface/approval.py - ApprovalGate.ask"]
    MAIN --> SBX["src/capabilities/sandbox.py - Sandbox"]
    MAIN --> GR["src/agentic/loop.py - GoalRunner"]
    GR --> MC

    GR --> MODE{"mode"}
    MODE -->|"Ask"| INT["src/agentic/interview.py - InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| SPEC["src/agentic/spec.py - Spec.parse_spec_sheet"]
    MODE -->|"Plan, default"| PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    MODE -->|"Execute"| PRUN["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]

    INT --> SPECV["src/agentic/spec.py - Spec.verify and spec_sheet"]
    SPECV --> SPECQ{"Spec complete?"}
    SPECQ -->|"no, ask again"| INT
    SPECQ -->|"yes"| PLAN
    SPEC --> PLAN

    PLAN --> RECALL["src/memory/memory.py - Memory.recall_both"]
    RECALL --> ADAPT["src/agentic/adapt.py - adapt_experience"]
    ADAPT --> DAGADAPT["src/agentic/dag.py - DAG.adapt_dag and DAG.to_plan_steps"]
    DAGADAPT --> PLAN

    PLAN --> RRP["src/agentic/planning.py - PlanningMixin._research_and_replan"]
    RRP --> RES["src/agentic/research.py - Researcher.research"]
    RES --> REPLANQ{"Replan needed?"}
    REPLANQ -->|"yes, up to MAX_REPLANS"| PLAN
    REPLANQ -->|"no"| PRUN

    PRUN --> DE["src/agentic/dag_executor.py - DAGExecutor.execute, execute_parallel, resume"]
    DE --> TR["src/capabilities/tools.py - ToolRegistry.call"]
    TR --> SBX
    PLUG["src/capabilities/plugins.py - PluginRegistry.call"] --> SBX
    SBX --> VER["src/agentic/verify.py - verify_plan"]
    VER --> VERQ{"Verified?"}
    VERQ -->|"no, under MAX_ATTEMPTS"| DE
    VERQ -->|"yes"| LIVE["src/agentic/loop.py - GoalRunner.run with live_actions"]

    LIVE --> APPR["src/interface/approval.py - ApprovalGate.ask"]
    APPR --> DEC{"Decision"}
    DEC -->|"approve"| LIVEEXEC["Live phase - approved actions only, verify, rollback on failure"]
    DEC -->|"reject or timeout, fail closed"| STOP["Run ends with report"]
    LIVEEXEC --> VERL["src/agentic/verify.py - verify_plan"]

    LIVEEXEC --> FIN["src/agentic/run_finalization.py - RunFinalizationMixin"]
    STOP --> FIN
    FIN --> DSTORE["src/agentic/dag_store.py - DagStore.learn"]
    FIN --> MEMREC["src/memory/memory.py - Memory.record_episodic"]
    FIN --> SL["src/capabilities/skill_lifecycle.py - LifecycleStore.record_success and record_failure"]
    FIN --> GOVREC["src/agentic/governor.py - Governor.record"]
    GOVREC --> DONE["Run report"]

    PLUG --> PREF["src/capabilities/plugins.py - preflight_plugin, plugin_scan.scan_plugin"]
    PREF --> PAGATE["src/interface/approval.py - ask_plugin_approval"]
    PAGATE --> PDEC{"Plugin approved?"}
    PDEC -->|"yes"| COMMIT["src/capabilities/plugins.py - commit_plugin and PluginRegistry.adopt"]
    PDEC -->|"no"| DISCARD["Plugin discarded"]
    COMMIT --> PLUG

    SL --> LEARNC["src/agentic/learn_cycle.py - run_learn_cycle"]
    LEARNC --> CONSOL["src/agentic/learn_cycle.py - _consolidate"]
    CONSOL --> LEARNC
```

## How it works

Everything starts at `src/system/main.py`, which parses the command line, loads `Config` from the environment and `.env`, and then uses `src/system/runtime.py` to assemble the run: the `Memory` framework, a `Governor` for file-based caps that fail closed, an `ApprovalGate`, a web researcher, and a `Sandbox`. The assembled pieces are handed to `GoalRunner` in `src/agentic/loop.py`, and all model traffic goes through the single `ModelClient` interface, whose concrete backends are chosen from configuration.

The mode decides how the goal becomes a specification. Ask mode runs `InterviewRunner`, which asks questions in chat until `Spec.verify` reports a complete spec, looping until the answers are sufficient; an attached spec sheet is parsed directly by `Spec.parse_spec_sheet`; Plan mode is the default and Execute mode runs straight through.

Planning recalls past episodes and knowledge through `Memory.recall_both`, backed by the SQLite+FAISS, Qdrant, or plain SQLite stores. Matching experience is adapted to the new goal by `adapt_experience` and `DAG.adapt_dag`, then flattened into plan steps. `PlanningMixin._research_and_replan` may send the plan back through `Researcher.research` for sourced facts, bounded by `MAX_REPLANS`, before `PlanRunMixin._execute_plan` takes over.

Execution runs the DAG through `DAGExecutor`, which checkpoints node results so an interrupted run can resume, and dispatches tool calls through `ToolRegistry` into the `Sandbox`. `verify_plan` judges outcomes from evidence in the workdir rather than model assertion. Failed steps are retried under `MAX_ATTEMPTS`; only what the human approves at `ApprovalGate.ask` reaches the live phase, and the gate fails closed on timeout. Finally, `RunFinalizationMixin` persists the DAG into `DagStore`, records the episode in `Memory`, updates skill lifecycle state, and reports usage to `Governor`, after which the idle `run_learn_cycle` consolidates the skill library.