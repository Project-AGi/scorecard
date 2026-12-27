# Architecture

Aidon is a single-process Python agent: the user hands it one goal in plain language, and `src/system/main.py` turns that goal into a run that plans, executes in a sandbox, verifies, asks a human to approve, and then learns from the result. Everything the run needs is assembled in `src/system/runtime.py`, which builds the approval gate, governor, memory, sandbox, and researcher, so the CLI and service startup share one wiring path.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language<br/>chat, WhatsApp, Slack, or CLI"]
    P["src/system/cli_parser.py<br/>build_parser"]
    M["src/system/main.py<br/>main(argv)"]
    W["src/system/cli_webui.py<br/>run_webui"]
    C["src/system/config.py<br/>Config.load(home)"]
    MC["src/system/model_client.py<br/>MetaModelAPIClient.client_for_config(config)<br/>HttpModelClient, NativeModelClient, FakeClient"]
    RT["src/system/runtime.py<br/>_cli_gate, _scheduled_gate, _make_governor,<br/>_make_memory, _run_sandbox, make_deep_researcher"]
    IR["src/agentic/interview.py<br/>InterviewRunner.start_from_message"]
    SP["src/agentic/spec.py<br/>Spec.verify, parse_spec_sheet"]
    MODE{"Mode chosen?"}
    GR["src/agentic/loop.py<br/>GoalRunner.run(goal, spec, research_report, live_actions)"]
    MEM["src/memory/memory.py<br/>Memory.recall_both, record_episodic, promote_to_ltm"]
    ST["src/memory/stores.py<br/>make_store, SQLiteFaissStore, QdrantStore"]
    RSH["src/agentic/research.py<br/>Researcher.research(question, urls, claims)"]
    PL["src/agentic/planning.py<br/>PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)"]
    RP["src/agentic/planning.py<br/>PlanningMixin._research_and_replan(plan, goal, spec)"]
    CP["src/agentic/loop.py<br/>GoalRunner._composed_plan(experiences, goal)"]
    AD["src/agentic/adapt.py<br/>adapt_experience, generalize_nodes, instantiate_template"]
    DAG["src/agentic/dag.py<br/>DAG.validate, topological_order, to_plan_steps"]
    DX["src/agentic/dag_executor.py<br/>DAGExecutor.execute, execute_parallel, resume"]
    GOV["src/agentic/governor.py<br/>Governor.check, record"]
    GC{"Budget within caps?"}
    PR["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan(goal, plan)"]
    TR["src/capabilities/tools.py<br/>ToolRegistry.call(name, args)"]
    SB["src/capabilities/sandbox.py<br/>Sandbox.run(command, env, input_text)"]
    OK{"Step ok?"}
    RP2{"Attempts left?<br/>MAX_ATTEMPTS, MAX_PLAN_REPAIRS"}
    VF["src/agentic/verify.py<br/>verify_plan(workdir, deliverables, criteria)"]
    AG["src/interface/approval.py<br/>ApprovalGate.ask(kind, title, body)"]
    DEC{"Decision?"}
    LIVE["src/agentic/plan_execution.py<br/>PlanExecutionMixin<br/>execute approved actions only"]
    ROLL{"Live verify passes?"}
    RF["src/agentic/run_finalization.py<br/>RunFinalizationMixin"]
    DS["src/agentic/dag_store.py<br/>DagStore.learn(goal, nodes)"]
    SL["src/capabilities/skill_lifecycle.py<br/>LifecycleStore.record_success, record_failure, governor_check"]
    LC["src/agentic/learn_cycle.py<br/>run_learn_cycle"]
    PF["src/capabilities/plugins.py<br/>PluginRegistry.adopt -> preflight_plugin<br/>scan_plugin -> ask_plugin_approval -> commit_plugin"]
    RPT["RunReport, format_run_stats"]

    U --> P
    P --> M
    M --> W
    M --> C
    C --> MC
    M --> RT
    RT --> AG
    RT --> GOV
    RT --> MEM
    RT --> SB
    RT --> RSH
    M --> GR
    GR --> MODE
    IR --> SP
    MODE -->|"Ask mode"| IR
    MODE -->|"attached spec sheet"| SP
    MODE -->|"Plan mode (default) or Execute mode"| GR
    IR -->|"verified Spec"| GR
    SP -->|"Spec or placeholders"| GR
    GR --> MEM
    MEM --> ST
    GR --> RSH
    RSH -->|"ResearchReport"| RP
    GR --> CP
    GR --> PL
    CP --> AD
    CP --> DAG
    AD --> DAG
    PL --> DAG
    RP -->|"replan"| PL
    DAG --> DX
    DX --> GOV
    GOV --> GC
    GC -->|"yes"| PR
    GC -->|"no, fail closed"| RPT
    PR --> TR
    TR --> SB
    SB --> OK
    OK -->|"yes"| VF
    OK -->|"no"| RP2
    RP2 -->|"yes"| TR
    RP2 -->|"no"| PL
    VF --> AG
    AG --> DEC
    DEC -->|"approve"| LIVE
    DEC -->|"reject or timeout, fail closed"| RPT
    LIVE --> ROLL
    ROLL -->|"yes"| RF
    ROLL -->|"no, rollback"| RPT
    RF --> DS
    RF --> MEM
    RF --> SL
    RF --> RPT
    MEM --> RF
    SL --> LC
    PF --> TR
    PF --> AG
```

## How it works

**Entry and wiring.** `main(argv)` parses the command line with `cli_parser.build_parser`, either hands off to `cli_webui.run_webui` for the browser surface or runs a goal directly. `Config.load(home)` supplies settings, and `model_client.MetaModelAPIClient.client_for_config(config)` produces the model client (`HttpModelClient`, `NativeModelClient`, or `FakeClient`) that every agentic phase calls through. `runtime.py` is the assembly point: `_cli_gate` and `_scheduled_gate` build the `ApprovalGate`, `_make_governor` builds the `Governor`, `_make_memory` builds `Memory` (lazily, via `_LazyMemory`), `_run_sandbox` builds the `Sandbox`, and `_make_web_researcher`/`make_deep_researcher` build the researcher.

**Mode and spec.** Plan mode is the default. Ask mode routes the message to `InterviewRunner.start_from_message`, which uses the model to ask questions until `Spec.verify()` passes; an attached sheet goes through `parse_spec_sheet` instead. Either way the run receives a `Spec` (or placeholders) before planning.

**Recall and research.** `GoalRunner` reads memory through `Memory.recall_both` and `conversation_context`, backed by whichever store `make_store` selects among `SQLiteFaissStore`, `QdrantStore`, `SQLiteStore`, or `InMemoryStore`. `Researcher.research` returns a `ResearchReport` of sourced facts, and `PlanningMixin._research_and_replan` can loop back into `_plan` when research changes the shape of the work.

**Plan as a DAG.** `_composed_plan` adapts recalled experience with `adapt_experience`, `generalize_nodes`, and `instantiate_template`; `DAG.validate`, `topological_order`, and `to_plan_steps` turn nodes into ordered steps. `DAGExecutor` runs them with per-node checkpoints, so `resume()` picks up where a crashed run stopped.

**Execute, verify, repair.** `PlanRunMixin._execute_plan` dispatches through `ToolRegistry.call` into `Sandbox.run`. Every `SandboxResult` is judged by `.ok()`; failures retry the tool up to `MAX_ATTEMPTS`, and exhausted plans fall back to `_plan` with a failure context bounded by `MAX_PLAN_REPAIRS`. `verify_plan` then checks deliverables against acceptance criteria by code.

**Approval and live run.** `ApprovalGate.ask` presents one decision card and returns a `Decision`; it fails closed on reject or timeout. Only approved actions run, via `PlanExecutionMixin`, and a failed live check triggers rollback.

**Learn.** `RunFinalizationMixin` persists the run: `DagStore.learn` saves the workflow for later adaptation, `Memory` records the episode, and `LifecycleStore` records skill successes and failures. Idle `run_learn_cycle` consolidates the library, while `PluginRegistry.adopt` grows new capabilities through preflight, `scan_plugin`, approval, and `commit_plugin`. Throughout, `Governor.check` enforces call, token, and learn caps and fails closed when exceeded.