# Architecture

## Diagram

```mermaid
flowchart TD
    U["Goal in plain language via chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main()"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    CFG --> RT["src/system/runtime.py - _make_memory, _run_workspace, _run_sandbox, _make_governor, _cli_gate"]
    RT --> STORE["src/memory/stores.py - make_store: SQLite+FAISS or Qdrant"]
    STORE --> MEM["src/memory/memory.py - Memory"]
    RT --> MC["src/system/model_client.py - MetaModelAPIClient, HttpModelClient, NativeModelClient"]
    MAIN --> GR["src/agentic/loop.py - GoalRunner.run"]
    MEM --> GR
    MC --> GR

    GR --> MODE{"Run mode"}
    MODE -->|"ask"| IV["src/agentic/interview.py - InterviewRunner.start_from_message"]
    IV --> SPEC["src/agentic/spec.py - Spec.verify, InterviewRunner._save_spec"]
    SPEC --> GR
    MODE -->|"attached spec sheet"| SHEET["src/agentic/spec.py - Spec.parse_spec_sheet"]
    SHEET --> GR
    MODE -->|"execute or plan"| RECALL["src/agentic/planning.py - PlanningMixin._memory_context"]
    RECALL --> MEM2["src/memory/memory.py - Memory.recall_both, conversation_history"]
    MEM2 --> HAVE{"Reusable experience above src/memory/experience.py - dag_similarity_threshold"}
    HAVE -->|"yes"| ADAPT["src/agentic/adapt.py - adapt_experience, instantiate_template"]
    ADAPT --> DAGADAPT["src/agentic/dag.py - DAG.adapt_dag, dag_from_experience"]
    HAVE -->|"no"| PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    DAGADAPT --> DAG["src/agentic/dag.py - DAG.validate, topological_order, to_plan_steps"]
    PLAN --> DAG
    DAG --> RESEARCH{"Research context needed"}
    RESEARCH -->|"yes"| RESEARCHER["src/agentic/research.py - Researcher.research"]
    RESEARCHER --> REPLAN{"Findings change the plan, MAX_REPLANS in src/agentic/planning.py"}
    REPLAN -->|"yes"| PLAN
    REPLAN -->|"no"| EXECPLAN
    RESEARCH -->|"no"| EXECPLAN["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]

    EXECPLAN --> EXEC["src/agentic/dag_executor.py - DAGExecutor.execute or resume"]
    EXEC --> TOOLS["src/capabilities/tools.py - ToolRegistry.call"]
    TOOLS --> SB["src/capabilities/sandbox.py - Sandbox.run in an isolated workdir"]
    SB --> VERIFY["src/agentic/verify.py - verify_plan, check_criterion, read_deliverable"]
    VERIFY --> PASS{"All acceptance criteria met"}
    PASS -->|"no"| ATTEMPTS{"Attempts left, MAX_ATTEMPTS in src/agentic/run_types.py"}
    ATTEMPTS -->|"yes"| REPAIR["src/capabilities/repair.py - repair only failed steps"]
    REPAIR --> EXEC
    ATTEMPTS -->|"no"| REPAIRS{"Plan repairs left, MAX_PLAN_REPAIRS in src/agentic/run_types.py"}
    REPAIRS -->|"yes"| PLAN
    REPAIRS -->|"no"| REVIEW["src/agentic/critic.py - critic review"]

    REVIEW --> VERIFY2{"Optional model second opinion, verifier_model"}
    VERIFY2 -->|"yes"| VM["src/agentic/verifier_model.py - model check of evidence"]
    VM --> LIVEQ{"Live action required"}
    VERIFY2 -->|"no"| LIVEQ
    LIVEQ -->|"yes"| APPROVAL["src/interface/approval.py - ApprovalGate.ask with ApprovalGate policy"]
    APPROVAL --> SIR["plan_is_reversible in src/agentic/run_types.py"]
    APPROVAL --> ADEC{"Decision: approve, reject, or timeout fail closed"}
    ADEC -->|"timeout or reject"| FINAL
    ADEC -->|"approve"| LIVE["Approved actions execute on the execution backend"]
    LIVE --> V2{"Verification after live}"}
    V2 -->|"fail and reversible"| ROLL["Rollback of the live step, RunReport in src/agentic/run_types.py"]
    ROLL --> FINAL["src/agentic/run_finalization.py - RunFinalizationMixin"]
    V2 -->|"pass"| FINAL
    LIVEQ -->|"no"| FINAL

    FINAL --> LEARN["src/agentic/dag_store.py - DagStore.learn"]
    FINAL --> EP["src/memory/memory.py - Memory.record_episodic, promote_to_ltm, prune"]
    FINAL --> TOOLQ{"Tools or skills missing"}
    TOOLQ -->|"yes"| GEN["src/capabilities/plugin_generation.py - plugin_generation"]
    GEN --> SCAN["src/capabilities/plugin_scan.py - scan_plugin, preflight_plugin"]
    SCAN --> PAPP{"ask_plugin_approval human approval"}
    PAPP -->|"yes"| COMMIT["src/capabilities/plugins.py - PluginRegistry.adopt, commit_plugin"]
    COMMIT --> TOOLS
    PAPP -->|"no"| SL["src/capabilities/skill_lifecycle.py - LifecycleStore.record_failure"]
    SL --> LEARN
    TOOLQ -->|"no"| LEARN
    LEARN --> GOV["src/agentic/governor.py - Governor.check and record"]
    GOV --> REPORT["src/agentic/loop.py - format_run_stats RunReport delivered"]
```

## How it works

A run starts at `src/system/main.py`, which loads `Config` from the Aidon home and asks `src/system/runtime.py` to build the long-lived parts of a session: the memory object, the sandbox backend, the governor counters, and an `ApprovalGate`. `runtime._make_memory` selects a vector store through `src/memory/stores.py` — SQLite with FAISS indexes by default, with Qdrant as the alternative — and `Memory` is wrapped in `_LazyMemory` so it is only initialized when a run needs it. Model access goes through one `ModelClient` interface, backed by `MetaModelAPIClient`, `HttpModelClient`, or `NativeModelClient`, so all agentic phases share the same transport.

`GoalRunner.run` in `src/agentic/loop.py` is the orchestrator. It composes its behaviour from mixins — `PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunSupportMixin`, `RunFinalizationMixin` — and reads its limits from `src/agentic/run_types.py` (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). Before planning it pulls recall context from memory; if `dag_similarity_threshold` matches a stored experience, `adapt_experience` and `DAG.adapt_dag` instantiate a saved workflow instead of planning from scratch, otherwise `PlanningMixin._plan` builds a fresh `DAG` which must satisfy `validate`, `topological_order`, and `to_plan_steps`.

Execution and verification are separate concerns. `PlanRunMixin._execute_plan` hands the DAG to `DAGExecutor`, which runs steps through `ToolRegistry.call` into an `Sandbox` isolated workdir, and checkpoints so a crashed run can `resume`. `verify_plan` and `check_criterion` read the actual deliverables, so success is evidence rather than model assertion; failures trigger `repair` on the failed steps only, then a plan-level repair, both bounded. Before anything goes live, `ApprovalGate.ask` produces a `Decision` and fails closed on timeout; `plan_is_reversible` decides whether rollback is possible.

Finalization hands results to `DagStore.learn` and `Memory.record_episodic`, and any missing capability is routed through plugin generation, `scan_plugin`/`preflight_plugin`, sandbox testing, and `PluginRegistry.adopt` on human approval, adopted tools becoming immediately callable. `Governor.check` and `record` keep call, token, and learn counts under file-based caps, and `format_run_stats` summarizes the run.