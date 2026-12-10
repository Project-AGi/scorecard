# Architecture

Aidon is a single-process, single-goal agent. One user goal enters through `src/system/main.py`, which builds the runtime objects it needs and hands the goal to `GoalRunner` in `src/agentic/loop.py`. Everything else in the goal path is a collaborator of that runner: a model client, a memory store, a governor, a sandbox, a tool registry, and an approval gate.

## Diagram

```mermaid
flowchart TD
    USER["User goal: CLI, chat, WhatsApp, Slack"] --> MAIN["src/system/main.py :: main(argv)"]
    MAIN --> CFG["src/system/config.py :: Config.load"]
    MAIN --> RT["src/system/runtime.py :: _make_memory, _make_governor, _run_sandbox, _cli_gate"]
    MAIN --> MC["src/system/model_client.py :: ModelClient"]
    MAIN --> GT["src/system/goal_tools.py :: _goal_extra_tools"]
    MAIN --> WEBUI["src/interface/cli_webui.py :: run_webui"]
    MAIN --> GR["src/agentic/loop.py :: GoalRunner"]

    RT --> MEM["src/memory/memory.py :: Memory"]
    RT --> GOV["src/agentic/governor.py :: Governor"]
    RT --> SBX["src/capabilities/sandbox.py :: Sandbox"]
    RT --> RES["src/agentic/research.py :: Researcher"]
    GOV -->|"budget"| GR

    GR --> MODE{"Mode?"}
    MODE -->|"Plan mode, default"| PLAN
    MODE -->|"Ask mode"| INT["src/agentic/interview.py :: InterviewRunner.start_from_message"]
    MODE -->|"Execute mode"| EXEC
    INT --> SHEET["src/agentic/interview.py :: load_attached_spec"]
    SHEET --> SPEC["src/agentic/spec.py :: Spec.verify"]
    INT --> SPEC
    SPEC -->|"spec incomplete, ask again"| INT
    SPEC -->|"verified spec"| GR

    GR --> MEMQ["src/agentic/planning.py :: PlanningMixin._memory_context"]
    MEMQ --> MEM
    MEM -->|"recalled episodes and knowledge"| MEMQ
    GR --> PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
    PLAN --> RES
    RES -->|"ResearchReport"| PLAN
    PLAN --> REPLAN{"Findings force a replan?"}
    REPLAN -->|"yes, within MAX_REPLANS"| REPLANFN["src/agentic/planning.py :: PlanningMixin._research_and_replan"]
    REPLANFN --> PLAN
    REPLAN -->|"no"| DAG

    EXP["src/memory/experience.py :: stored experience"] --> ADAPT["src/agentic/adapt.py :: adapt_experience"]
    ADAPT --> DAGADAPT["src/agentic/dag.py :: DAG.adapt_dag"]
    DAGADAPT --> DAG
    DAGSTORE["src/agentic/dag_store.py :: DagStore.get"] --> DAG
    DAG["src/agentic/dag.py :: DAG.validate, topological_order, to_plan_steps"] --> EXEC["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]
    DAG --> DAGEX["src/agentic/dag_executor.py :: DAGExecutor.execute, resume"]
    DAGEX -->|"checkpointed node results"| DAGEX

    EXEC --> STEP{"Next ready step?"}
    STEP -->|"sandbox tool"| TOOLS["src/capabilities/tools.py :: ToolRegistry.call"]
    TOOLS --> SBX
    STEP -->|"plugin tool"| PLUG["src/capabilities/plugins.py :: PluginRegistry.call"]
    PLUG --> SBX
    STEP -->|"live action"| GATE["src/interface/approval.py :: ApprovalGate.ask"]
    GATE --> DEC{"Decision"}
    DEC -->|"approve"| LIVE["execution_backend live run"]
    DEC -->|"reject"| PLAN
    DEC -->|"timeout, fail closed"| FAIL["src/agentic/run_types.py :: RunReport"]

    TOOLS --> VERIFY["src/agentic/verify.py :: verify_plan"]
    LIVE --> VERIFY
    VERIFY --> VDEC{"Acceptance criteria met?"}
    VDEC -->|"no, attempts left under MAX_ATTEMPTS"| REPAIR["repair failed step"]
    REPAIR --> STEP
    VDEC -->|"no, attempts exhausted"| FAIL
    VDEC -->|"yes"| FINAL["src/agentic/run_finalization.py :: RunFinalizationMixin"]

    FINAL --> MEM
    FINAL --> DAGSTORE
    FINAL --> LEARN["src/capabilities/skill_lifecycle.py :: LifecycleStore.record_success"]
    FINAL --> STATS["src/agentic/loop.py :: format_run_stats"]
```

## How it works

`main(argv)` is the only entry point in the snapshot that assembles a run. It loads `Config`, then uses `runtime.py` helpers to build the collaborators: `_make_memory` (or the lazy `_LazyMemory` wrapper), `_make_governor`, `_run_sandbox`/`_run_workspace` for the `Sandbox`, `_make_web_researcher`/`make_deep_researcher`, and `_cli_gate` or `_scheduled_gate` for the `ApprovalGate`. It also pulls extra tools from `goal_tools._goal_extra_tools` and picks a `ModelClient` implementation (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, or `FakeClient`). `run_webui` is the alternate front end imported by the same module.

`GoalRunner` is deliberately a composite: it inherits `PlanningMixin`, `PlanExecutionMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunSupportMixin`, `RunFinalizationMixin`, and `CapabilityInterviewMixin`, so planning, dispatch, verification, and finalization are separate files rather than one long function. Its constructor takes the client, sandbox, gate, memory, plugins, execution backend, budget, trace, researcher, router, and mode, which is the whole dependency surface of a run.

Mode selection happens before planning. Ask mode runs `InterviewRunner`, which can also ingest an attached spec sheet via `load_attached_spec` and `spec.parse_spec_sheet`; the resulting `Spec` is checked by `Spec.verify` and only a verified spec is passed into `GoalRunner.run`. Plan mode is the default and goes straight to planning; Execute mode skips the interview entirely.

Planning is memory- and research-grounded. `PlanningMixin._memory_context` queries `Memory` (which delegates to a store chosen by `stores.make_store`), `Researcher.research` returns a `ResearchReport` of sourced facts, and `_research_and_replan` can loop back into `_plan` up to `MAX_REPLANS`. The plan is a `DAG`: nodes are validated, topologically ordered, and converted with `to_plan_steps`. Saved experience can be adapted instead of re-planned through `adapt_experience` and `DAG.adapt_dag`, and `DagStore` supplies stored graphs. `DAGExecutor` runs a DAG with per-node checkpoints so a crashed run can resume.

Execution is sandbox-first. `PlanRunMixin._execute_plan` dispatches steps through `ToolRegistry.call` or `PluginRegistry.call`, both of which run inside `Sandbox.run` and return a `SandboxResult`. Anything consequential goes through `ApprovalGate.ask`, which returns a `Decision`; a timeout fails closed rather than proceeding. `verify_plan` then checks deliverables against acceptance criteria by reading files, not by trusting model output. Failed steps are repaired and retried up to `MAX_ATTEMPTS`; exhausted attempts produce a `RunReport`. On success, `RunFinalizationMixin` records the outcome back into `Memory`, persists the DAG through `DagStore`, updates skill state via `LifecycleStore`, and reports stats with `format_run_stats`. The `Governor` caps calls, tokens, and learns per conversation and fails closed when exceeded.