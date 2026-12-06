# Architecture

Aidon turns one plain-language goal into a verified result by moving it through a fixed pipeline: entry point, mode selection, research, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and finally learning. This document describes that pipeline using only the components present in the pinned snapshot.

## Diagram

```mermaid
flowchart TD
    GOAL["User goal in chat, WhatsApp, Slack, or CLI"]
    GOAL --> MAIN["src/system/main.py - main(argv)"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    MAIN --> RT["src/system/runtime.py - _make_memory, _make_governor, _cli_gate, _run_sandbox, _make_web_researcher"]
    RT --> MC["src/system/model_client.py - MetaModelAPIClient.client_for_config returns ModelClient"]
    RT --> MEM["src/memory/memory.py - Memory behind _LazyMemory"]
    MEM --> EMB["src/memory/embedder.py - Embedder"]
    MEM --> MKS["src/memory/stores.py - make_store"]
    MKS --> BACK{"Memory backend"}
    BACK -->|sqlite-faiss| SFS["SQLiteFaissStore"]
    BACK -->|qdrant| QDR["QdrantStore"]
    BACK -->|sqlite| SQLS["SQLiteStore"]
    RT --> GOV["src/agentic/governor.py - Governor"]
    RT --> SBX["src/capabilities/sandbox.py - Sandbox"]
    RT --> RES["src/agentic/research.py - Researcher.research"]
    MAIN --> RUNNER["src/agentic/loop.py - GoalRunner"]
    RUNNER --> RUN["GoalRunner.run(goal, spec, research_report, live_actions)"]
    RUN --> MODE{"Selected mode"}
    MODE -->|Ask| INT["src/agentic/interview.py - InterviewRunner.start_from_message"]
    MODE -->|attached spec sheet| LOAD["src/agentic/interview.py - InterviewRunner.load_attached_spec"]
    MODE -->|Plan or Execute| RES
    INT --> SPEC["src/agentic/spec.py - Spec.verify"]
    LOAD --> SPEC
    SPEC --> SPECOK{"Spec verified"}
    SPECOK -->|no, ask again| INT
    SPECOK -->|yes| RES
    RES --> REPORT["src/agentic/research.py - ResearchReport"]
    REPORT --> PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    PLAN --> MEMCTX["src/agentic/planning.py - PlanningMixin._memory_context"]
    MEMCTX --> MEM
    PLAN --> DAGN["src/agentic/dag.py - DAG, DAGNode, topological_order, to_plan_steps"]
    DAGN --> ADAPTQ{"Saved DAG matches this goal"}
    ADAPTQ -->|yes| ADAPT["src/agentic/adapt.py - adapt_experience and DAG.adapt_dag"]
    ADAPT --> DAGN
    ADAPTQ -->|no| RQ{"Research needed"}
    RQ -->|yes| RRP["src/agentic/planning.py - PlanningMixin._research_and_replan"]
    RRP --> RES
    RQ -->|no| EXEC["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    EXEC --> DAGE["src/agentic/dag_executor.py - DAGExecutor.execute or execute_parallel"]
    DAGE --> CKPT{"Checkpoint already stored for node"}
    CKPT -->|yes| SKIP["DAGExecutor.resume reuses stored result"]
    SKIP --> TOOLS
    CKPT -->|no| TOOLS["src/capabilities/tools.py - ToolRegistry.call"]
    TOOLS --> SBX
    SBX --> SRES{"SandboxResult.ok"}
    SRES -->|no, transient| DAGE
    SRES -->|no, step failed| REPAIR["src/agentic/plan_run.py - repair failed steps, MAX_ATTEMPTS and MAX_PLAN_REPAIRS"]
    REPAIR --> DAGE
    SRES -->|yes| VERIFY["src/agentic/verify.py - verify_plan(workdir, deliverables, criteria)"]
    VERIFY --> VOK{"All criteria met"}
    VOK -->|no, attempts remain| REPAIR
    VOK -->|yes| GATE["src/interface/approval.py - ApprovalGate.ask"]
    GATE --> DEC{"Decision"}
    DEC -->|timeout, fail closed| STOP["Run stops, nothing goes live"]
    DEC -->|reject| STOP
    DEC -->|approve| LIVE["Live execution of approved actions through Sandbox and ToolRegistry"]
    LIVE --> LOK{"Live verification passed"}
    LOK -->|no| REV{"plan_is_reversible in src/agentic/run_types.py"}
    REV -->|yes| RB["Rollback of live changes"]
    REV -->|no| STOP
    RB --> STOP
    LOK -->|yes| FIN["src/agentic/run_finalization.py - RunFinalizationMixin"]
    FIN --> DS["src/agentic/dag_store.py - DagStore.learn and save"]
    FIN --> MEMW["src/memory/memory.py - Memory.record_episodic and promote_to_ltm"]
    FIN --> LIFE["src/capabilities/skill_lifecycle.py - LifecycleStore.record_success"]
    FIN --> GREC["src/agentic/governor.py - Governor.record"]
    MEMW --> MEM
    DS --> MEM
    RUN --> CAPQ{"Capability missing for this goal"}
    CAPQ -->|yes| CI["src/agentic/capability_interview.py - CapabilityInterviewMixin"]
    CI --> ADOPT["src/capabilities/plugins.py - PluginRegistry.adopt"]
    ADOPT --> SCAN["src/capabilities/plugins.py - preflight_plugin and scan_plugin"]
    SCAN --> CLEAN{"Scan clean"}
    CLEAN -->|no| STOP
    CLEAN -->|yes| PAG["src/capabilities/plugins.py - ask_plugin_approval"]
    PAG --> PAD{"Approval decision"}
    PAD -->|reject| STOP
    PAD -->|approve| COMMIT["src/capabilities/plugins.py - commit_plugin"]
    COMMIT --> LIFE
    COMMIT --> TOOLS
    LIFE --> LCY["src/agentic/learn_cycle.py - run_learn_cycle"]
    LCY --> GCHK["src/capabilities/skill_lifecycle.py - LifecycleStore.governor_check"]
    GCHK --> GOV
```

## How it works

Everything starts in `src/system/main.py`. `main(argv)` loads `Config` from the environment and `.env`, then uses the helpers in `src/system/runtime.py` to build the run: `_make_memory` (wrapped in `_LazyMemory` so memory is only constructed on first use), `_make_governor`, `_cli_gate` or `_scheduled_gate` to produce an `ApprovalGate`, `_run_sandbox`/`_run_workspace` to produce a `Sandbox`, and `_make_web_researcher`/`make_deep_researcher`. Model access is normalised behind `ModelClient` in `src/system/model_client.py`, which `MetaModelAPIClient.client_for_config` selects from configuration. The assembled pieces are handed to `GoalRunner` in `src/agentic/loop.py`, whose `run(goal, spec, research_report, live_actions)` is the single goal-execution entry point.

Before planning, the goal is turned into a verified specification. `InterviewRunner` in `src/agentic/interview.py` either interviews the user (`start_from_message`) or ingests an attached sheet (`load_attached_spec`); both paths end at `Spec.verify` in `src/agentic/spec.py`, and an unverified spec loops back into the interview. Facts come from `Researcher.research`, which returns a `ResearchReport` rather than model assertions.

Planning is a DAG, not a list. `PlanningMixin._plan` pulls context from `Memory.recall_both` and failure lessons, then builds `DAG`/`DAGNode` structures in `src/agentic/dag.py`. If a saved workflow matches, `adapt_experience` and `DAG.adapt_dag` rewrite it for the new goal instead of replaying it. If research is still needed, `_research_and_replan` loops back through the researcher up to `MAX_REPLANS`.

Execution runs through `PlanRunMixin._execute_plan` into `DAGExecutor`, which checkpoints each node so `resume()` can skip completed work, and dispatches through `ToolRegistry.call` into `Sandbox.run`. Failures are classified: transient failures retry, step failures trigger repair bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. `verify_plan` in `src/agentic/verify.py` then checks deliverables by code, reading files in the workdir and evaluating criteria.

Only after verification does `ApprovalGate.ask` present the decision card; a timeout fails closed. Approved actions execute live, are re-verified, and roll back if `plan_is_reversible`. Finally, `RunFinalizationMixin` persists the outcome: `DagStore.learn` saves the workflow, `Memory.record_episodic`/`promote_to_ltm` store the episode, `LifecycleStore.record_success` advances the skill lifecycle, and `Governor.record` books the spend. Missing capabilities take a parallel path through `CapabilityInterviewMixin`, `PluginRegistry.adopt`, `preflight_plugin`/`scan_plugin`, and `ask_plugin_approval`, so a plugin becomes callable only after a clean scan and human approval.