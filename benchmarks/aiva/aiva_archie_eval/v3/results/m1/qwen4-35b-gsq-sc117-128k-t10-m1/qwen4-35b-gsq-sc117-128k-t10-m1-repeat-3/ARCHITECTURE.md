# Architecture

Aidon is a single-process, file-based agent whose goal-execution path runs from a command-line entry point through a goal loop into a sandbox, a human approval gate, and finally a learn-and-finalize step. This document describes only that path, as evidenced by the pinned snapshot of `src/`.

## Diagram

```mermaid
flowchart TD
    U["User goal typed in chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py: main"]
    MAIN --> CFG["src/system/config.py: Config.load"]
    MAIN --> RT["src/system/runtime.py: _make_memory, _make_governor, _run_sandbox, _cli_gate, _make_web_researcher"]
    RT --> MEM["src/memory/memory.py: Memory over src/memory/stores.py stores"]
    RT --> GOV["src/agentic/governor.py: Governor"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox"]
    RT --> CLI["src/system/model_client.py: ModelClient"]
    MAIN --> GR["src/agentic/loop.py: GoalRunner"]
    GR --> MODE{"Mode selection"}
    MODE -->|"Ask mode"| IVS["src/agentic/interview.py: InterviewRunner.start_from_message"]
    IVS --> SPEC["src/agentic/spec.py: Spec.verify and spec_sheet"]
    SPEC --> SCHK{"Spec verified"}
    SCHK -->|"incomplete"| IVQ["Ask the next interview question"] --> IVS
    SCHK -->|"verified"| GR
    MODE -->|"attached spec sheet"| LSP["src/agentic/interview.py: load_attached_spec"] --> SPEC
    MODE -->|"Plan mode, default"| RUN["src/agentic/loop.py: GoalRunner.run"]
    MODE -->|"Execute mode"| RUN
    RUN --> MEMQ["src/memory/memory.py: conversation_context and recall_both"]
    MEM --> MEMQ
    RUN --> EXP["src/agentic/loop.py: _composed_plan and _propose_join_step"]
    EXP --> ADAPT["src/agentic/adapt.py: adapt_experience"]
    ADAPT --> DAGAD["src/agentic/dag.py: dag_from_experience and adapt_dag"]
    DAGAD --> PLAN
    MEMQ --> PLAN["src/agentic/planning.py: _plan"]
    PLAN --> DAGB["src/agentic/dag.py: DAG and DAGNode"]
    DAGB --> RESEARCH["src/agentic/planning.py: _research_and_replan"]
    RESEARCH --> RES["src/agentic/research.py: Researcher.research returns ResearchReport"]
    RESEARCH --> RCHK{"Replan after research"}
    RCHK -->|"yes"| PLAN
    RCHK -->|"no"| EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    EXEC --> DAGX["src/agentic/dag_executor.py: DAGExecutor.execute, execute_parallel, resume"]
    DAGX --> TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    TOOLS --> SBX
    TOOLS --> PLUG["src/capabilities/plugins.py: PluginRegistry.call"]
    PLUG --> PREF["src/capabilities/plugins.py: preflight_plugin"]
    PREF --> PAG["src/capabilities/plugins.py: ask_plugin_approval"]
    PAG --> COMMIT["src/capabilities/plugins.py: commit_plugin"]
    SBX --> VERIFY["src/agentic/verify.py: verify_plan and check_criterion"]
    VERIFY --> VCHK{"Step verification passed"}
    VCHK -->|"no, repair failed steps only"| EXEC
    VCHK -->|"yes"| GATE["src/interface/approval.py: ApprovalGate.ask"]
    GATE --> DCHK{"Human decision"}
    DCHK -->|"timeout or reject"| CLOSED["Fail closed, no live action"]
    DCHK -->|"approve"| LIVE["Live execution of approved actions only"]
    LIVE --> LVERIFY["src/agentic/verify.py: verify_plan"]
    LVERIFY --> LCHK{"Live check passed"}
    LCHK -->|"no"| ROLL["Rollback"]
    LCHK -->|"yes"| LEARN["Learn: src/agentic/dag_store.py: DagStore.save and learn, Memory.record"]
    ROLL --> FIN
    LEARN --> FIN["src/agentic/run_finalization.py: RunFinalizationMixin"]
    FIN --> REPORT["RunReport and format_run_stats"]
```

## How it works

A goal enters through `src/system/main.py`, which loads `Config` from the Aidon home and asks `src/system/runtime.py` to build the run's collaborators: a `Memory` instance, a `Governor` for caps, a `Sandbox`, an `ApprovalGate`, and a model client. The assembled pieces are handed to `GoalRunner` in `src/agentic/loop.py`, which is the only component that orchestrates a run.

The mode decision happens before planning. Ask mode routes to `InterviewRunner`, which converses until `Spec.verify` is satisfied, then hands the verified spec to the goal loop; an attached spec sheet is parsed by the same path; Plan mode is the default and Execute mode skips straight to execution.

Inside the loop, `PlanningMixin` pulls conversation context and failure lessons from memory, recalls past episodes, and may adapt a stored workflow via `adapt_experience` and `DAG.adapt_dag` before `_composed_plan` joins candidate DAGs. `_plan` produces steps and deliverables, and `_research_and_replan` may loop back with a `ResearchReport` from `Researcher`.

Execution is delegated to `PlanRunMixin._execute_plan`, which runs the DAG through `DAGExecutor` (with checkpoint resume) and `ToolRegistry.call`, which either invokes a plugin through `PluginRegistry` or runs a command in `Sandbox`. Results are checked by `verify.py` rather than by assertion; failed steps are repaired and re-executed up to `MAX_ATTEMPTS`, which is the repair cycle shown in the diagram. Only after verification does `ApprovalGate.ask` present the decision card, which fails closed on timeout or rejection. Approved actions run live, are verified again, and roll back on failure. The run then persists the DAG and lessons through `DagStore` and `Memory`, and `RunFinalizationMixin` emits the `RunReport`.