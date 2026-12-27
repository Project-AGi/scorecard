# Architecture

Aidon's goal-execution path is a single pipeline that starts at the command-line entry point and ends in a run report, with the human approval gate and the memory/experience library wired into it as control points. `src/system/main.py` parses the goal, and `src/system/runtime.py` builds every collaborator the run needs: `Config` from `src/system/config.py`, a `ModelClient` from `src/system/model_client.py`, a `Memory` from `src/memory/memory.py` (backed by `src/memory/stores.py`), a `Sandbox` from `src/capabilities/sandbox.py`, an `ApprovalGate` from `src/interface/approval.py`, a `Governor` from `src/agentic/governor.py`, and a `Researcher` from `src/agentic/research.py`. Those objects are handed to `GoalRunner` in `src/agentic/loop.py`, whose `run()` method is the orchestrator.

From there the run branches on mode. Ask mode runs `InterviewRunner` in `src/agentic/interview.py`, which loops question and answer until `Spec.verify()` in `src/agentic/spec.py` reports a verified specification; an attached sheet takes the same path through `load_attached_spec` and `parse_spec_sheet`. Plan mode and Execute mode both reach `PlanningMixin._plan` in `src/agentic/planning.py`, which first pulls context from memory (`Memory.recall_both`) and from the researcher's source-backed `ResearchReport`, then produces steps and a DAG that is checked with `DAG.validate_strict`.

Execution is `PlanRunMixin._execute_plan` in `src/agentic/plan_run.py` driving `DAGExecutor` in `src/agentic/dag_executor.py`, which checkpoints each node so an interrupted run can `resume`. Node work goes through `ToolRegistry.call` in `src/capabilities/tools.py` into `Sandbox.run`, and adopted plugin tools go through `PluginRegistry.call` in `src/capabilities/plugins.py`. Every attempt is judged by code in `src/agentic/verify.py` (`verify_plan` plus the derived criteria helpers); failures are repaired and retried up to `MAX_ATTEMPTS`, and invalid plans are re-planned up to `MAX_REPLANS`. When verification passes, `ApprovalGate.ask` puts one decision card in front of the human; a reject or a timeout fails closed. Approved live work is verified again, then learned: `DagStore.learn` persists the DAG, `LifecycleStore.record_success` advances the skill state, and `Governor.record` books the spend. Next time, `adapt_experience` and `adapt_dag` pull that saved workflow back into planning instead of re-planning from scratch.

## Diagram

```mermaid
flowchart TD
    U["User goal: chat, WhatsApp, Slack, or command line"] --> M["src/system/main.py main()"]
    M --> CP["src/system/cli_parser.py build_parser"]
    CP --> M
    M --> RT["src/system/runtime.py: _make_memory, _run_sandbox, _run_workspace, _cli_gate, _make_governor, _make_web_researcher"]
    RT --> CFG["src/system/config.py Config.load"]
    RT --> MC["src/system/model_client.py ModelClient.chat_response"]
    RT --> MEM["src/memory/memory.py Memory: recall_both, record"]
    MEM --> ST["src/memory/stores.py make_store: SQLite+FAISS or Qdrant"]
    RT --> SBX["src/capabilities/sandbox.py Sandbox.run"]
    RT --> GATE["src/interface/approval.py ApprovalGate.ask"]
    RT --> GOV["src/agentic/governor.py Governor: check and record"]
    RT --> RES["src/agentic/research.py Researcher.research"]
    M --> GR["src/agentic/loop.py GoalRunner.run"]
    GR --> MC
    GR --> GOV
    GOV -->|over cap| REP
    GOV -->|within cap| MODE{"Mode selected"}
    MODE -->|Ask| IV["src/agentic/interview.py InterviewRunner.start_from_message"]
    MODE -->|attached spec sheet| LDS["src/agentic/interview.py load_attached_spec"]
    LDS --> SPV
    MODE -->|Plan or Execute| MEMQ["src/agentic/planning.py _memory_context"]
    MEMQ --> MEM
    IV --> SPV["src/agentic/spec.py Spec.verify"]
    SPV --> SPQ{"Spec verified"}
    SPQ -->|no, ask again| IV
    SPQ -->|yes| PL
    RES --> PL["src/agentic/planning.py _plan"]
    MEM --> AD["src/agentic/adapt.py adapt_experience and src/agentic/dag.py adapt_dag"]
    AD --> PL
    PL --> DAGV["src/agentic/dag.py DAG.validate_strict"]
    DAGV --> DAGQ{"DAG valid"}
    DAGQ -->|no, replan up to MAX_REPLANS| PL
    DAGQ -->|yes| PR["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    PR --> DGE["src/agentic/dag_executor.py DAGExecutor.execute"]
    DGE --> CKQ{"Checkpoint present for node"}
    CKQ -->|yes| RES2["src/agentic/dag_executor.py DAGExecutor.resume"]
    RES2 --> TD
    CKQ -->|no| TD["src/capabilities/tools.py ToolRegistry.call"]
    TD --> SBX
    TD --> PC["src/capabilities/plugins.py PluginRegistry.call"]
    SBX --> VP["src/agentic/verify.py verify_plan"]
    VP --> VQ{"All criteria pass"}
    VQ -->|no, under MAX_ATTEMPTS| FIX["Repair failed step: src/agentic/plan_run.py and src/agentic/dag.py DAG.modify"]
    FIX --> DGE
    VQ -->|yes| AP["src/interface/approval.py ApprovalGate.ask"]
    AP --> DECQ{"Human decision"}
    DECQ -->|reject or timeout, fail closed| REP
    DECQ -->|approve| LIVE["Live execution in src/capabilities/sandbox.py Sandbox"]
    LIVE --> VP
    VQ -->|yes| LEARN["src/agentic/dag_store.py DagStore.learn"]
    LEARN --> LIFE["src/capabilities/skill_lifecycle.py LifecycleStore.record_success"]
    LEARN --> GOV
    LEARN --> MEM
    LIFE --> PL
    REP["src/agentic/run_types.py RunReport and format_run_stats"] --> ENDN["src/system/main.py prints run stats"]
```

## How it works

The entry point and the runtime factory are deliberately separated: `main.py` does argument handling and printing, while `runtime.py` owns object construction, so the same wiring can be reused by the WebUI and service startup paths. `GoalRunner` receives fully built dependencies rather than creating them, which is why the approval gate, the governor, the sandbox, and the memory store can all be swapped or gated by configuration.

Three loops make the system self-correcting rather than linear. The interview loop keeps asking until `Spec.verify()` is satisfied, so an under-specified goal cannot reach planning. The plan loop re-plans while `DAG.validate_strict` rejects the graph, bounded by `MAX_REPLANS`. The execution loop retries only the failed step, bounded by `MAX_ATTEMPTS`, and `DAGExecutor` checkpoints each node so a crash resumes instead of restarting. Verification is code-first via `verify.py`, with the model only as an optional second opinion, so "done" is decided by evidence read back out of the workdir.

The human gate sits after sandbox verification and before live work, and it fails closed: a timeout or a rejection ends the run in a `RunReport` rather than proceeding. Successful runs are then persisted, and the persistence is not a dead end — `adapt_experience` and `adapt_dag` feed saved DAGs back into `_plan`, so a similar goal inherits a workflow instead of paying for a fresh one.