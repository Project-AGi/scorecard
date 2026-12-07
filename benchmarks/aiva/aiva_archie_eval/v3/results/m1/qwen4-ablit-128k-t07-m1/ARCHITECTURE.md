# Architecture

Aidon is a single-process, locally run agent. `src/system/main.py` is the entry point: it loads `Config` from the Aidon home, builds the model client through `src/system/model_client.py`, and hands the goal to `GoalRunner` in `src/agentic/loop.py`. `src/system/runtime.py` is the composition root for a run — it builds the `Memory` object (`_make_memory`, backed by `src/memory/stores.py`), the `Sandbox` (`_run_sandbox`, `src/capabilities/sandbox.py`), the budget `Governor` (`_make_governor`, `src/agentic/governor.py`), the researcher, and the `ApprovalGate` (`_cli_gate`, `src/interface/approval.py`). Those objects are injected into the runner rather than discovered by it, which keeps the loop testable and keeps every side effect behind a seam.

## Diagram

```mermaid
flowchart TD
    GOAL["User goal in plain language"] --> MAIN["src/system/main.py main"]
    MAIN --> CFG["src/system/config.py Config.load"]
    MAIN --> WEBUI["src/system/cli_webui.py run_webui"]
    MAIN --> RT["src/system/runtime.py"]
    RT --> MEMOBJ["src/memory/memory.py Memory via stores.make_store"]
    RT --> SBX["src/capabilities/sandbox.py Sandbox"]
    RT --> GOV["src/agentic/governor.py Governor"]
    RT --> GATE["src/interface/approval.py ApprovalGate"]
    MAIN --> MODEL["src/system/model_client.py client_for_config"]
    MAIN --> RUNNER["src/agentic/loop.py GoalRunner"]
    RUNNER --> MODEL
    RUNNER --> MODE{"Plan mode or Ask mode"}
    MODE -->|Ask mode| IV["src/agentic/interview.py InterviewRunner.start_from_message"]
    IV --> SPEC["src/agentic/spec.py Spec.verify"]
    SPEC --> SPECOK{"Spec verified"}
    SPECOK -->|missing fields| IV
    MODE -->|Plan mode| PLAN
    SPECOK -->|verified| PLAN["src/agentic/planning.py PlanningMixin._plan"]
    PLAN --> RECALL["src/memory/memory.py Memory.recall_both"]
    PLAN --> SIM{"Similar saved DAG found"}
    SIM -->|yes| ADAPT["src/agentic/adapt.py adapt_experience"]
    ADAPT --> DAGADAPT["src/agentic/dag.py adapt_dag"]
    SIM -->|no| DAGNEW["src/agentic/dag.py DAG"]
    DAGADAPT --> DAG["src/agentic/dag.py DAG.validate and topological_order"]
    DAGNEW --> DAG
    DAG --> DAGOK{"DAG valid"}
    DAGOK -->|repair plan| PLAN
    DAGOK -->|valid| RES{"Research needed"}
    RES -->|yes| RESQ["src/agentic/research.py Researcher.research"]
    RESQ --> REPLAN["src/agentic/planning.py _research_and_replan"]
    REPLAN --> PLAN
    RES -->|no| EXEC["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    EXEC --> EXE["src/agentic/dag_executor.py DAGExecutor.execute"]
    EXE --> TOOLS["src/capabilities/tools.py ToolRegistry.call"]
    TOOLS --> PLUGINS["src/capabilities/plugins.py PluginRegistry.call"]
    TOOLS --> SBX
    SBX --> RESOUT["src/capabilities/sandbox.py SandboxResult"]
    RESOUT --> VERIFY["src/agentic/verify.py verify_plan"]
    VERIFY --> PASS{"All criteria pass"}
    PASS -->|no and attempts remain| REPAIR["src/capabilities/repair.py"]
    REPAIR --> EXE
    PASS -->|yes| LIVE{"Live action required"}
    LIVE -->|no| FINAL
    LIVE -->|yes| ASK["src/interface/approval.py ApprovalGate.ask"]
    ASK --> DEC{"Human decision"}
    DEC -->|approve| LIVEEXEC["src/capabilities/sandbox.py live run"]
    DEC -->|reject or timeout| FINAL
    LIVEEXEC --> VERIFY2["src/agentic/verify.py verify_plan"]
    VERIFY2 --> OK2{"Verified"}
    OK2 -->|no| ROLLBACK["Rollback and stop the run"]
    OK2 -->|yes| FINAL["src/agentic/run_finalization.py RunFinalizationMixin"]
    FINAL --> LEARN["src/agentic/dag_store.py DagStore.learn"]
    FINAL --> EPISODE["src/memory/memory.py Memory.record_episodic"]
    FINAL --> SKILL["src/capabilities/skill_lifecycle.py LifecycleStore.record_success"]
    FINAL --> BUDGET["src/agentic/governor.py Governor.record"]
    FINAL --> REPORT["RunReport and format_run_stats"]
```

## How it works

The run order is fixed and deliberately boring: configure, recall, plan, validate, execute in isolation, verify by code, ask a human, then learn. `main.py` parses the goal, and `runtime.py` supplies the long-lived objects the loop needs, so `GoalRunner` never constructs infrastructure itself.

The goal is turned into a `Spec` (`src/agentic/spec.py`) either directly in Plan mode or through `InterviewRunner` in Ask mode, which loops until `Spec.verify` passes; an attached spec sheet is parsed by the same code path. Planning (`src/agentic/planning.py`) first pulls context from memory and looks for a similar saved DAG: `DAG.adapt_dag` and `adapt.adapt_experience` instantiate a past workflow for the new goal instead of rebuilding one, and `DagStore` is what makes those workflows recallable. The candidate DAG is validated and topologically ordered in `src/agentic/dag.py`; an invalid plan is repaired and replanned rather than executed. Research (`src/agentic/research.py`) is optional and feeds `_research_and_replan`, so facts enter the plan with sources attached.

Execution is the only place with real side effects. `DAGExecutor` walks the graph with crash-resume checkpoints and dispatches steps through `ToolRegistry` and `PluginRegistry` (plugins pass `preflight_plugin`/`scan_plugin` and need human approval before `commit_plugin`), all running inside `Sandbox`, which enforces workdir confinement and resource limits. Verification is code, not assertion: `verify.plan` reads deliverables and checks criteria, and only failing steps are sent to repair, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` from `run_types`.

Anything consequential then stops at `ApprovalGate.ask`, which fails closed on timeout. Approved work runs live and is verified again, with rollback on failure. Finally `RunFinalizationMixin` persists what happened: the DAG into `DagStore`, the episode into `Memory`, skill state into `LifecycleStore`, and budget usage into `Governor`, producing a `RunReport`. `learn_cycle.run_learn_cycle` performs the same kind of consolidation over the skill library when the agent is idle.