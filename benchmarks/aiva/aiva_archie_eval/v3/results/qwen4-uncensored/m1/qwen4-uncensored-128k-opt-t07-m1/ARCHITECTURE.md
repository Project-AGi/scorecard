# Architecture

Aidon is a single-process goal runner. `src/system/main.py` parses the invocation, loads `Config`, and uses the helpers in `src/system/runtime.py` to stand up the run: a `ModelClient` (Ollama-native or Baseten/Meta HTTP), the memory stack, the governor, the approval gate, the sandbox, and the web researcher. All of that is handed to `GoalRunner` in `src/agentic/loop.py`, whose `run(goal, spec, research_report, live_actions)` is the spine of the architecture. The runner is assembled from mixins — `PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `CapabilityInterviewMixin`, `RunFinalizationMixin`, `RunSupportMixin` — so the loop itself stays small and each phase lives in its own module.

The first branch is the mode. Plan mode is the default and goes straight to research and planning. Ask mode hands off to `InterviewRunner`, which asks clarifying questions in conversation, records the exchanges, and asks the human to approve the result; `Spec.verify` then turns the answers into a verified specification. An attached spec sheet skips the interview entirely and is parsed and verified the same way. Execute mode runs straight through.

Planning is recall-first. The runner queries memory for past episodes and knowledge, and if a similar saved workflow exists it is adapted rather than replayed (`adapt_experience`, `adapt_dag`, `compose_dags`). Otherwise `PlanningMixin._plan` builds a plan from the spec, the research report, the failure lessons, and the trusted skills in the prompt.

Execution is a bounded loop. `PlanRunMixin._execute_plan` walks the steps, `DAGExecutor` runs them with crash-resume checkpoints, and `ToolRegistry` / `PluginRegistry` dispatch tool calls into `Sandbox.run`. Every step's deliverables are checked by code in `verify_plan`, with an optional model second opinion. Failures repair only the failed steps, up to `MAX_ATTEMPTS`, and a plan may be rebuilt with failure context up to the replan caps — the two cycles that keep the run from looping forever.

Nothing unproven goes live. One approval card is presented through `ApprovalGate.ask`, which fails closed on timeout. Approved actions execute in the live backend, are re-verified, and roll back on failure; rejection or timeout ends the run without side effects.

Finally, the run is learned from: `RunFinalizationMixin` writes the DAG into `DagStore`, records the episode in memory, updates the skill lifecycle store, and records governor usage, so the next similar goal recalls and adapts instead of re-planning. Tool and skill creation runs alongside this: a generated plugin is sandbox-tested, scanned, accepted, and adopted only on human approval, after which its tools are immediately callable inside the same execution loop.

## Diagram

```mermaid
flowchart TD
    GOAL["User goal — WebUI chat, WhatsApp, Slack, or CLI"]
    MAIN["src/system/main.py — main(argv)"]
    PARSER["src/system/cli_parser.py — build_parser"]
    WEBUI["src/interface/cli_webui.py — run_webui"]
    CFG["src/system/config.py — Config.load / ensure_home"]
    RT["src/system/runtime.py — _run_sandbox, _run_workspace, _make_memory, _make_governor, _make_web_researcher, _cli_gate, _network_available"]
    CLIENT["src/system/model_client.py — MetaModelAPIClient.client_for_config → HttpModelClient / NativeModelClient"]
    MEM["src/memory/memory.py — Memory (stores.py, embedder.py)"]
    GOV["src/agentic/governor.py — Governor.check / record"]
    SBX["src/capabilities/sandbox.py — Sandbox.run → SandboxResult"]
    RUNNER["src/agentic/loop.py — GoalRunner.run(goal, spec, research_report, live_actions)"]
    TRACE["src/agentic/trace.py / budgets.py — trace and budget accounting"]

    MODE{"Mode?"}
    IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
    IVQ["InterviewRunner._reply / _record_exchange → ApprovalGate.ask(approve)"]
    NEEDQ{"More questions needed?"}
    SHEET["InterviewRunner.load_attached_spec → spec.parse_spec_sheet"]
    SPEC["src/agentic/spec.py — Spec.verify / spec_sheet"]

    RES["src/agentic/research.py — Researcher.research → ResearchReport"]
    DEEP["src/agentic/deep_research.py — deep researcher"]

    RECALL["Memory.recall_both — episodes and knowledge"]
    LIB["src/agentic/dag_store.py — DagStore.list_dags / get"]
    HIT{"Reusable workflow found?"}
    ADAPT["src/agentic/adapt.py — adapt_experience<br/>src/agentic/dag.py — adapt_dag / compose_dags / combine_dags"]
    PLAN["src/agentic/planning.py — PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)"]
    SKILLS["src/capabilities/skill_library.py — trusted skills in plan prompts"]

    PR["src/agentic/plan_run.py — PlanRunMixin._execute_plan(goal, plan)"]
    NEXT{"Next step ready?"}
    EXE["src/agentic/dag_executor.py — DAGExecutor.execute / execute_parallel / resume"]
    DISPATCH["src/agentic/tool_dispatch.py — ToolDispatchMixin"]
    TOOLS["src/capabilities/tools.py — ToolRegistry.call"]
    PLUG["src/capabilities/plugins.py — PluginRegistry.call"]
    VERIFY["src/agentic/verify.py — verify_plan(workdir, deliverables, criteria)"]
    MV["src/agentic/verifier_model.py — optional model second opinion"]
    OK{"Criteria satisfied?"}
    REPAIR["src/capabilities/repair.py — repair failed steps"]
    ATT{"Attempts left (MAX_ATTEMPTS)?"}
    REPLAN{"Plan repairs left (MAX_PLAN_REPAIRS / MAX_REPLANS)?"}

    GATE["src/interface/approval.py — ApprovalGate.ask → Decision (fail-closed on timeout)"]
    DEC{"Decision?"}
    LIVE["Live execution — approved actions only (src/agentic/plan_execution.py, PlanExecutionMixin)"]
    RVERIFY["Re-verify with verify_plan"]
    PASSED{"Passed?"}
    ROLLBACK["Rollback via versioned writes — src/agentic/file_versions.py"]

    FIN["src/agentic/run_finalization.py — RunFinalizationMixin → RunReport"]
    DAGSAVE["src/agentic/dag_store.py — DagStore.learn / save"]
    MEMREC["Memory.record_episodic / promote_to_ltm / record_summary"]
    LIFE["src/capabilities/skill_lifecycle.py — LifecycleStore.record_success / record_failure"]
    REPORT["src/interface/report.py / result_delivery.py — report and delivery"]

    GEN["src/system/goal_tool_creation.py — create a tool or skill"]
    PGEN["src/capabilities/plugin_generation.py"]
    PTEST["src/capabilities/skill_test_backend.py — sandbox test"]
    SCAN["src/capabilities/plugin_scan.py — scan_plugin"]
    ACCEPT["src/capabilities/plugin_acceptance.py"]
    PADOPT{"Human approves adoption?"}
    ADOPT["PluginRegistry.adopt → commit_plugin"]

    GOAL --> MAIN
    MAIN --> PARSER
    MAIN --> WEBUI
    MAIN --> CFG
    MAIN --> RT
    MAIN --> CLIENT
    MAIN --> RUNNER
    RT --> CFG
    RT --> MEM
    RT --> GOV
    RT --> SBX
    RT --> RES
    RT --> DEEP
    RUNNER --> TRACE
    RUNNER --> MODE

    MODE -->|"Ask"| IV
    IV --> NEEDQ
    NEEDQ -->|yes| IVQ
    IVQ --> NEEDQ
    NEEDQ -->|no| SPEC
    MODE -->|"spec sheet attached"| SHEET
    SHEET --> SPEC
    MODE -->|"Plan (default)"| RES
    SPEC --> RES
    RES --> RECALL
    RECALL --> LIB
    LIB --> HIT
    HIT -->|yes| ADAPT
    HIT -->|no| PLAN
    ADAPT --> PLAN
    SKILLS --> PLAN

    PLAN --> PR
    MODE -->|"Execute — straight through"| PR
    PR --> NEXT
    NEXT -->|yes| EXE
    EXE --> DISPATCH
    DISPATCH --> TOOLS
    DISPATCH --> PLUG
    TOOLS --> SBX
    PLUG --> SBX
    SBX --> VERIFY
    VERIFY --> MV
    MV --> OK
    OK -->|no| REPAIR
    REPAIR --> ATT
    ATT -->|yes| NEXT
    ATT -->|no| REPLAN
    REPLAN -->|yes, with failure_context| PLAN
    REPLAN -->|no| GATE
    OK -->|yes| GATE

    GATE --> DEC
    DEC -->|approve| LIVE
    LIVE --> RVERIFY
    RVERIFY --> PASSED
    PASSED -->|no| ROLLBACK
    PASSED -->|yes| FIN
    ROLLBACK --> FIN
    DEC -->|"reject or timeout"| FIN

    FIN --> DAGSAVE
    FIN --> MEMREC
    FIN --> LIFE
    FIN --> REPORT
    DAGSAVE -.->|"next similar goal recalls it"| LIB

    GEN --> PGEN
    PGEN --> PTEST
    PTEST --> SCAN
    SCAN --> ACCEPT
    ACCEPT --> PADOPT
    PADOPT -->|yes| ADOPT
    ADOPT --> PLUG
    PADOPT -->|no| SCAN

    GOV -.-> GOVREC["Governor.record"]
```

## How it works

The run order is fixed and visible in the diagram. `main()` is thin: it parses arguments, loads configuration from `$AIDON_HOME/.env`, and delegates construction to `runtime.py`, which is the only place that knows how to build a memory store, a governor, a sandbox backend, a researcher, and an approval gate for a given run. `GoalRunner` receives those as constructor arguments and never builds them itself, which is why the same runner can be driven from the CLI, the WebUI, or a scheduled trigger.

Mode selection is the first real branch. Ask mode is a conversation, not a form: `InterviewRunner` asks, records each exchange, and asks the human to approve the assembled `Spec`, whose `verify()` fills the placeholders. Plan mode skips all of that and treats the goal as already specified. Execute mode skips the interview, the approval card, and the research round.

Research and recall happen before planning on purpose. `Researcher.research` returns facts with sources rather than model assertions, and memory recall checks whether a DAG for a similar goal already exists in `DagStore`. When one does, `adapt_experience` and `adapt_dag` rewrite its arguments and nodes for the new goal instead of spending tokens planning from scratch. Only the difference between recalled and cold planning is the adaptation step; both paths land in `PlanningMixin._plan`.

The execution loop is bounded on two axes. Per-step, failed steps are repaired up to `MAX_ATTEMPTS`; per-plan, the whole plan may be rebuilt with failure context up to the replan caps. `DAGExecutor` checkpoints each node so a crash resumes rather than restarts, and verification is code-first — `verify_plan` reads deliverables out of the workdir and checks criteria — with the model verifier as an opt-in second opinion.

The human decision is the gate between sandbox and live. `ApprovalGate.ask` returns a `Decision` and fails closed if nobody answers, so an unanswered card means no side effects. Approved actions run again in the live backend, are re-verified, and roll back through versioned writes if verification fails.

Learning closes the cycle. Finalization writes the DAG back to the library, records the episode, updates skill lifecycle state, and reports the outcome — which is what makes the recall branch at the top of the next run hit. Tool creation feeds the same loop from the side: a generated plugin is sandbox-tested, scanned for unsafe patterns, and adopted only on approval, after which `PluginRegistry.call` makes it available immediately.