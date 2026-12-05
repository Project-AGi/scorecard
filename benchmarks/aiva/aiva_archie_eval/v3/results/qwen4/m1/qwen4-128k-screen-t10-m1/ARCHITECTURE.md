# Architecture

Aidon turns one natural-language goal into a verified run. The whole path is coordinated by `GoalRunner` in `src/agentic/loop.py`, which is assembled from mixins (`PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `PlanExecutionMixin`, `RunFinalizationMixin`, `RunSupportMixin`, `CapabilityInterviewMixin`), by a shared `Config`/runtime layer in `src/system/`, and by three collaborators: a `ModelClient`, a `Sandbox`, memory, and an `ApprovalGate`.

# Diagram

```merchart stub
```

```mermaid
flowchart TD
    U["User goal in natural language"] --> MAIN["src/system/main.py<br/>main(argv)"]
    MAIN --> PARSER["src/system/cli_parser.py<br/>build_parser"]
    MAIN --> CONFIG["src/system/config.py<br/>Config.load / Config.ensure_home / workdir"]
    MAIN --> SURFACE{"Which surface?"}
    SURFACE -->|"goal run"| RUNTIME["src/system/runtime.py<br/>_make_memory _run_sandbox _run_workspace _cli_gate _make_governor _make_web_researcher"]
    SURFACE -->|"WebUI"| WEBUI["src/system/cli_webui.py<br/>run_webui"]
    CONFIG --> MODEL["src/system/model_client.py<br/>client_for_config"]
    RUNTIME --> MODEL
    MODEL --> CLIENT["HttpModelClient<br/>NativeModelClient<br/>MetaModelAPIClient"]
    RUNTIME --> GOV["src/agentic/governor.py<br/>Governor.check"]
    GOV --> RUNNER["src/agentic/loop.py<br/>GoalRunner"]
    RUNNER --> GT["src/system/goal_tools.py<br/>_goal_extra_tools"]
    GT --> RUNNER

    RUNNER --> MODE{"mode and question_ask"}
    MODE -->|"ask"| INT["src/agentic/interview.py<br/>InterviewRunner.start_from_message"]
    INT --> SPECMODEL["src/agentic/spec.py<br/>Spec and Spec.verify"]
    SPECMODEL --> VERIFIED{"spec verified"}
    VERIFIED -->|"no, further question up to max_questions"| INT
    VERIFIED -->|"yes"| GATE0["src/interface/approval.py<br/>ApprovalGate.ask"]
    MODE -->|"attached spec sheet"| ATTACH["src/agentic/interview.py<br/>load_attached_spec"]
    ATTACH --> PARSE["src/agentic/spec.py<br/>parse_spec_sheet"]
    PARSE --> GATE0

    MODE -->|"plan, the default"| RECALL["src/memory/memory.py<br/>Memory.recall_both / conversation_context"]
    RECALL --> HIT{"past experience or DAG similar enough"}
    HIT -->|"yes"| ADAPT["src/agentic/adapt.py<br/>adapt_experience"]
    ADAPT --> DAGADAPT["src/agentic/dag.py<br/>dag_from_experience / adapt_dag"]
    HIT -->|"no"| PLAN["src/agentic/planning.py<br/>PlanningMixin._plan"]
    DAGADAPT --> COMPOSE["src/agentic/dag.py<br/>compose_dags / combine_dags"]
    COMPOSE --> STEPS["src/agentic/dag.py<br/>DAG.to_plan_steps"]
    STEPS --> PLAN

    PLAN --> IMG{"image edit goal"}
    IMG -->|"yes"| FB["src/agentic/planning.py<br/>_fallback_image_edit_plan"]
    IMG -->|"no"| CLIENT
    FB --> MEMCTX
    CLIENT --> MEMCTX["src/agentic/planning.py<br/>_memory_context"]
    MEMCTX --> RESEARCH
    CLIENT --> RESEARCH["src/agentic/planning.py<br/>_research_and_replan"]

    RESEARCH --> NEEDS{"plan needs research"}
    NEEDS -->|"yes"| RES["src/agentic/research.py<br/>Researcher.research"]
    RES --> REPORT["src/agentic/research.py<br/>ResearchReport and Source"]
    REPORT --> REPLAN{"replan still allowed, MAX_REPLANS"}
    REPLAN -->|"yes, loop back with research_context"| PLAN
    REPLAN -->|"no"| EXECPLAN

    EXECPLAN["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan"] --> RUNLOOP
    RUNLOOP["src/agentic/loop.py<br/>run_react"] --> TOOLDISP["src/agentic/tool_dispatch.py<br/>ToolDispatchMixin"]
    TOOLDISP --> REG["src/capabilities/tools.py<br/>ToolRegistry.call"]
    TOOLDISP -->|"plugin tool"| PREG["src/capabilities/plugins.py<br/>PluginRegistry.call"]
    PREG --> PREFLIGHT["src/capabilities/plugins.py<br/>preflight_plugin"]
    PREFLIGHT --> SCAN["plugin_scan<br/>scan_plugin"]
    SCAN -->|"unsafe findings"| REJECTP["approval Decision, plugin not adopted"]
    SCAN -->|"clean"| APPROVE0["src/interface/approval.py<br/>ApprovalGate.ask"]
    APPROVE0 -->|"approved"| COMMIT["src/capabilities/plugins.py<br/>commit_plugin"]
    APPROVE0 -->|"rejected or timed out, fails closed"| REJECTP
    REG --> SANDBOX["src/capabilities/sandbox.py<br/>Sandbox.run"]
    COMMIT --> REG
    PREG --> SANDBOX
    SANDBOX --> RESLT["SandboxResult"]

    RESLT --> VERIFY{"verify_plan, criteria met"}
    VERIFY -->|"no, repairs left, MAX_PLAN_REPAIRS and MAX_ATTEMPTS"| REPAIR["src/agentic/plan_run.py<br/>repair failed steps only, MAX_REPLANS"]
    REPAIR --> EXECPLAN
    VERIFY -->|"yes"| MODE2{"consequential live action"}
    MODE2 -->|"yes"| GATE1["src/interface/approval.py<br/>ApprovalGate.ask"]
    GATE1 -->|"approved, live_actions"| LIVE["PlanExecutionMixin<br/>execute only approved steps"]
    GATE1 -->|"rejected or timeout, fails closed"| FIN["src/agentic/run_finalization.py<br/>RunFinalizationMixin"]
    MODE2 -->|"sandbox only"| FIN
    LIVE --> FINAL{"verified on the live side"}
    FINAL -->|"yes"| FIN
    FINAL -->|"no, rollback"| FIN

    FIN --> GOVREC["src/agentic/governor.py<br/>Governor.record"]
    FIN --> LEARN["src/agentic/dag_store.py<br/>DagStore.learn"]
    FIN --> MEMREC["src/memory/memory.py<br/>Memory.record_episodic / remember"]
    FIN --> LIFE["src/capabilities/skill_lifecycle.py<br/>LifecycleStore.record_success / record_failure"]
    FIN --> REPORTS["src/agentic/run_support.py and src/interface/report.py<br/>run report"]
    MEMREC --> NEXT["next similar goal recalled by Memory and reused by DagAdapt"]
    NEXT --> HIT
    LEARN --> NEXT
    LIFE --> NEXT

    START([goal start]) --> SURFACE
    START --> GATEMEM
    GATEMEM["src/system/runtime.py<br/>_cli_gate builds ApprovalGate"] --> GOV
    GATEMEM --> MEMMAKE["src/system/runtime.py<br/>_LazyMemory / _make_memory"]
    MEMMAKE --> RECALL
```

# How it works

**Entry and assembly.** `src/system/main.py` parses arguments with `cli_parser.build_parser`, loads `Config` (`Config.load`, `ensure_home`, `workdir`, `library_dir`), and then either starts the WebUI through `cli_webui.run_webui` or runs a goal. Before a goal runs, `src/system/runtime.py` builds the collaborators the loop needs: `_make_memory`/`_LazyMemory` for memory, `_run_sandbox`/`_run_workspace` for the execution workdir, `_cli_gate` (or `_scheduled_gate`) for the `ApprovalGate`, `_make_governor` for budget caps, and `_make_web_researcher`/`make_deep_researcher` for research, plus `_network_available` to decide whether network access exists. A model is obtained from `model_client.client_for_config`, which selects `HttpModelClient`, `NativeModelClient`, or `MetaModelAPIClient`; `FakeClient` stands in for offline testing. `Governor.check` then refuses the run if per-conversation call, token, or learn caps are already spent.

**Framing the goal.** `GoalRunner.run(goal, spec, research_report, live_actions)` branches on `mode`. Plan mode is the default and planning begins from memory. Ask mode runs `InterviewRunner.start_from_message`, which asks questions and uses `Spec.verify` to decide whether the spec is complete; an incomplete spec loops back for another question up to `max_questions`. An attached spec sheet skips the interview via `load_attached_spec` and `spec.parse_spec_sheet`. Both verified paths pass through `ApprovalGate.ask` before planning continues.

**Recall before planning.** Memory (`Memory.recall_both`, `conversation_context`) supplies past episodes and knowledge, and `_memory_context` / `_memory_query_variants` turn them into prompt context. If a prior workflow is similar enough, `adapt.adapt_experience` and `dag.adapt_dag` adjust it, `compose_dags`/`combine_dags` join several, and `DAG.to_plan_steps` yields steps; otherwise `PlanningMixin._plan` builds one from scratch (with `_fallback_image_edit_plan` for image edits). `_research_and_replan` may call `Researcher.research`, returning a `ResearchReport` of `Source`-backed facts, and feeds `research_context` back into `_plan` as long as `MAX_REPLANS` allows.

**Execution and verification.** `PlanRunMixin._execute_plan` and `run_react` drive steps, dispatching through `ToolDispatchMixin` to `ToolRegistry.call` (the only tools the loop executes directly) or to `PluginRegistry.call`. Both ultimately command `Sandbox.run`, returning a `SandboxResult`. Plugin tools are pre-flighted by `preflight_plugin` and `plugin_scan.scan_plugin`; unsafe findings stop adoption, otherwise the approval gate decides and `commit_plugin` makes the tools usable. Results are checked by `verify.verify_plan` (with `check_criterion`, `read_deliverable`) rather than by model assertion. Failures repair only the failed steps, bounded by `MAX_PLAN_REPAIRS` and `MAX_ATTEMPTS`, and loop back into execution.

**Approval, live action, and learning.** Consequential actions pass through `ApprovalGate.ask`; only a `Decision` of approve leads to live execution of the approved subset, and rejection or timeout fails closed. `RunFinalizationMixin` closes the loop: memory records the episode, `DagStore.learn` stores the workflow, `LifecycleStore.record_success`/`record_failure` update skill state, `Governor.record` accounts for cost, and `src/interface/report.py` reports the run. Because those stored workflows are recalled by `Memory` at the start of the next similar goal, later runs adapt instead of re-planning.