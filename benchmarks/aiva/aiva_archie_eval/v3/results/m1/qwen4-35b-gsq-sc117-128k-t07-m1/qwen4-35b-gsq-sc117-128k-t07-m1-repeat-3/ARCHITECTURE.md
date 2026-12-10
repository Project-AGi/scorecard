# Architecture

Aidon is a single-process agent whose whole purpose is to take one natural-language goal and carry it to a verified, human-approved completion. The architecture is a pipeline with three safety seams: a specification seam (the goal must become a verified `Spec` before it is planned), a sandbox seam (work runs isolated and is checked by code before anything is claimed done), and an approval seam (no consequential action goes live without a human `Decision`). Everything else — memory, research, DAG planning, tool adoption — feeds into or out of those seams.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language: chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py :: main(argv)"]
    MAIN --> CFG["src/system/config.py :: Config.load"]
    MAIN --> RT["src/system/runtime.py :: _make_memory, _make_governor, _cli_gate, _run_workspace, _run_sandbox, _network_available, make_deep_researcher"]
    MAIN --> MC["src/system/model_client.py :: ModelClient via MetaModelAPIClient.client_for_config"]
    RT --> GOV["src/agentic/governor.py :: Governor.check"]
    RT --> MEM["src/memory/memory.py :: Memory"]
    MEM --> STORE["src/memory/stores.py :: make_store - SQLite+FAISS, Qdrant, or InMemory"]
    MAIN --> GR["src/agentic/loop.py :: GoalRunner.run(goal, spec, research_report, live_actions)"]
    MC --> GR
    MEM --> GR
    GOV --> GR
    GR --> MODE{"Mode selected"}
    MODE -->|"Ask"| IV["src/agentic/interview.py :: InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| PARSE["src/agentic/spec.py :: Spec.parse_spec_sheet"]
    MODE -->|"Plan, the default"| PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
    MODE -->|"Execute"| EXEC["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]
    IV --> SPEC["src/agentic/spec.py :: Spec.verify"]
    PARSE --> SPEC
    SPEC -->|"spec incomplete, ask again"| IV
    SPEC -->|"verified spec"| PLAN
    PLAN --> RECALL["src/memory/memory.py :: Memory.recall_both"]
    PLAN --> ADAPT["src/agentic/adapt.py :: adapt_experience"]
    ADAPT --> DAGAD["src/agentic/dag.py :: DAG.adapt_dag"]
    DAGAD --> DAG["src/agentic/dag.py :: DAG.to_plan_steps"]
    RECALL --> DAG
    PLAN --> RES["src/agentic/research.py :: Researcher.research"]
    RES --> REPLAN["src/agentic/planning.py :: PlanningMixin._research_and_replan"]
    REPLAN --> REPLANQ{"Replan needed, within MAX_REPLANS"}
    REPLANQ -->|"yes, replan with research context"| PLAN
    REPLANQ -->|"no"| EXEC
    EXEC --> DISPATCH["src/agentic/tool_dispatch.py :: ToolDispatchMixin"]
    DISPATCH --> TOOLS["src/capabilities/tools.py :: ToolRegistry.call"]
    EXEC --> SANDBOX["src/capabilities/sandbox.py :: Sandbox.run in isolated workdir"]
    EXEC --> DAGX["src/agentic/dag_executor.py :: DAGExecutor.execute, execute_parallel, or resume"]
    DAGX --> SANDBOX
    SANDBOX --> VERIFY["src/agentic/verify.py :: verify_plan on deliverables and criteria"]
    TOOLS --> VERIFY
    VERIFY --> VERDICT{"All criteria met"}
    VERDICT -->|"no, repair failed steps only"| ATTEMPTS{"Attempts left, MAX_ATTEMPTS"}
    ATTEMPTS -->|"yes, retry the failed step"| SANDBOX
    ATTEMPTS -->|"no, run fails closed"| FIN["src/agentic/run_finalization.py :: RunFinalizationMixin"]
    VERDICT -->|"yes"| VMODE{"Model verifier requested, off by default"}
    VMODE -->|"yes"| VM["src/agentic/verifier_model.py"]
    VMODE -->|"no"| GATE["src/interface/approval.py :: ApprovalGate.ask"]
    VM --> GATE
    GATE --> DEC{"Human Decision"}
    DEC -->|"approve"| LIVE["Live execution of approved steps only"]
    DEC -->|"reject or timeout, fail closed"| FIN
    LIVE --> LIVEV["src/agentic/verify.py :: verify_plan on live results"]
    LIVEV -->|"verified"| FIN
    LIVEV -->|"failed, rollback"| FIN
    FIN --> DAGSTORE["src/agentic/dag_store.py :: DagStore.learn"]
    DAGSTORE --> MEMREC["src/memory/memory.py :: Memory.record_episodic"]
    MEMREC --> LIFE["src/capabilities/skill_lifecycle.py :: LifecycleStore.record_success or record_failure"]
    LIFE --> GOVR["src/agentic/governor.py :: Governor.record"]
    GR --> PLUG["src/capabilities/plugins.py :: PluginRegistry.adopt"]
    PLUG --> SCAN["src/capabilities/plugin_scan.py :: preflight_plugin, scan_plugin, ask_plugin_approval"]
    SCAN --> GATE
    SCAN --> COMMIT["src/capabilities/plugins.py :: commit_plugin"]
    COMMIT --> TOOLS
```

## How it works

`src/system/main.py` is the only entry point. It parses arguments with `cli_parser`, loads `Config`, and uses `src/system/runtime.py` to build the run's collaborators: a lazily constructed `Memory`, a `Governor` for call, token, and learn caps, an approval gate (`_cli_gate` or `_scheduled_gate`), the sandbox or workspace backend, and a researcher. The model is a single `ModelClient` interface, so the agentic reasoning model is interchangeable behind `MetaModelAPIClient`.

`GoalRunner.run` in `src/agentic/loop.py` is the goal loop. It composes behaviour from mixins — `PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin` — and always begins by fixing the goal. In Ask mode, `InterviewRunner` interviews the user in chat until `Spec.verify` passes; an attached spec sheet is parsed by `Spec.parse_spec_sheet` instead. Plan mode is the default and Execute mode skips straight to execution.

Planning recalls past episodes and knowledge through `Memory.recall_both`, adapts a saved workflow with `adapt_experience` and `DAG.adapt_dag`, and converts the DAG into plan steps. Research via `Researcher.research` supplies sourced facts, and `_research_and_replan` may loop back to planning within `MAX_REPLANS`.

Execution runs steps in `Sandbox.run` inside an isolated workdir, dispatching tools through `ToolRegistry.call`, with `DAGExecutor` providing parallel execution and crash-resume checkpoints. `verify_plan` then checks deliverables and acceptance criteria by code; failed steps are repaired up to `MAX_ATTEMPTS`, and an optional model verifier can add a second opinion. Only after that does `ApprovalGate.ask` present one decision card, failing closed on timeout. Approved steps run live, are verified again, and roll back on failure.

`RunFinalizationMixin` closes the loop: `DagStore.learn` persists the DAG, `Memory.record_episodic` stores the episode, `LifecycleStore` records skill success or failure, and `Governor.record` updates caps. Tool and skill creation runs through `PluginRegistry.adopt`, which preflights and scans a plugin and then asks the same approval gate before committing it into the tool registry.