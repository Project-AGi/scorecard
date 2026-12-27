# Architecture

Aidon is one goal-execution pipeline wrapped in a fixed order: understand the goal, gather context, plan it as a DAG, run it inside a sandbox, verify the work by code, ask a human before anything goes live, then persist what was learned. The diagram below traces that path across the files that actually wire together in the pinned snapshot; every node is a component from `src/`, and every edge corresponds to a call or import that exists in that snapshot.

## Diagram

```mermaid
flowchart TD
    U["User goal in chat, WhatsApp, Slack, WebUI, or --cli"] --> M["src/system/main.py main(argv)"]
    M --> CFG["src/system/config.py Config.load and ensure_home"]
    CFG --> RT["src/system/runtime.py _cli_gate, _make_governor, _make_memory, _run_sandbox"]
    RT --> RTR["Routing: src/interface/surfaces.py, src/system/model_router.py, src/agentic/semantic_router.py, src/agentic/clef_router.py"]
    RTR --> MODE{"Mode for this run?"}
    MODE -->|Ask| IR["src/agentic/interview.py InterviewRunner.start_from_message and ensure_template"]
    MODE -->|"Execute from attached spec sheet"| SPEC["src/agentic/spec.py parse_spec_sheet and load_attached_spec"]
    MODE -->|"Plan, the default"| GR["src/agentic/loop.py GoalRunner.run(goal, spec, research_report, live_actions)"]
    IR --> SPECV["src/agentic/spec.py Spec.verify, spec_sheet, spec_sheet_md"]
    SPECV --> SPEC
    SPEC --> GR
    GR --> GATE0["src/agentic/governor.py Governor.check(conversation_id, calls, tokens, learns)"]
    GATE0 --> MEM["src/memory/memory.py Memory.recall_both, conversation_context, conversation_history"]
    MEM --> STQ{"Attached or cached spec already verified?"}
    STQ -->|yes| PL
    STQ -->|no| IR2["src/agentic/interview.py InterviewRunner._reply and exchanges, enforced by src/interface/mode_stops.py"]
    IR2 --> SPECV
    GR --> EXPQ{"Reuse a saved workflow?"}
    EXPQ -->|yes| ADAPT["src/agentic/adapt.py adapt_experience, generalize_nodes, instantiate_template with src/memory/experience.py dag_similarity_threshold and goal_shape_for"]
    EXPQ -->|no| PL["src/agentic/planning.py PlanningMixin._plan with _memory_context and _failure_lessons_note"]
    ADAPT --> DAGV
    PL --> MC["src/system/model_client.py ModelClient.chat_response(messages, sampling, tools), prompts and tiers from src/system/model_router.py"]
    MC --> RESQ{"Web or YouTube research needed?"}
    RESQ -->|yes| RES["src/agentic/research.py Researcher.fetch and Researcher.research with Source and ResearchReport, built by runtime.py make_deep_researcher and _make_web_researcher"]
    RESQ -->|no| PLR["Plan and step set: src/agentic/run_types.py Plan, Step, and src/agentic/step_lines.py"]
    RES --> REP["src/agentic/planning.py PlanningMixin._research_and_replan"]
    REP --> PL
    PL --> PLR
    PLR --> DAGV["src/agentic/dag.py DAG.validate, validate_strict, topological_order, to_plan_steps, with DAGNode nodes"]
    DAGV --> EXQ{"Crash resume needed for this run_id?"}
    EXQ -->|yes| DEXR["src/agentic/dag_executor.py DAGExecutor.resume, partial_results, _get_checkpoint"]
    EXQ -->|no| DEX["src/agentic/dag_executor.py DAGExecutor.execute or execute_parallel"]
    DEXR --> STEP
    DEX --> STEP["src/capabilities/sandbox.py Sandbox.run for each step, with src/agentic/plan_execution.py PlanExecutionMixin and src/agentic/tool_dispatch.py ToolDispatchMixin"]
    STEP --> TOOLQ{"Direct sandbox tool instead of a command?"}
    TOOLQ -->|yes| TR["src/capabilities/tools.py ToolRegistry.call(name, args) over src/capabilities/tool_catalog.py and plugins"]
    TOOLQ -->|no| SR["src/capabilities/sandbox.py SandboxResult from the isolated backend: bwrap argv, resource limits, or declare no isolation"]
    TR --> VF
    SR --> VF["src/agentic/verify.py verify_plan, check_criterion, read_deliverable, budget_currency_criteria"]
    VF --> OST{"Every acceptance criterion met?"}
    OST -->|"no, within MAX_ATTEMPTS and MAX_PLAN_REPAIRS from run_types.py"| RPC["src/agentic/planning.py PlanningMixin._plan with failure_context, plus src/capabilities/repair.py and src/agentic/run_support.py"]
    RPC --> STEP
    OST -->|yes| ROWN["src/capabilities/skill_lifecycle.py LifecycleStore.record_success or record_failure with governor_check"]
    ROWN --> RV{"Is a live action pending?"}
    RV -->|no| RPT2["src/agentic/run_types.py RunReport, format_run_stats and format_elapsed from src/agentic/loop.py"]
    RV -->|yes| AGATE["src/interface/approval.py ApprovalGate.ask(kind, title, body)"]
    AGATE --> DEC{"Decision, Decision approve or reject, fail closed on timeout"}
    DEC -->|"reject or timeout"| RPT2
    DEC -->|approve| LIVE["src/capabilities/sandbox.py live execution through src/capabilities/execution.py and src/capabilities/mission.py, plan_is_reversible from run_types.py"]
    LIVE --> LVE{"Live run verified?"}
    LVE -->|yes| RPT2
    LVE -->|"no, reversible"| ROLL["src/agentic/plan_execution.py rollback via src/capabilities/file_versions.py versions"]
    ROLL --> RPT2
    RPT2 --> FIN["src/agentic/run_finalization.py RunFinalizationMixin and src/agentic/delivery_summary.py"]
    FIN --> LEARN["src/agentic/dag_store.py DagStore.save and DagStore.learn(dag_id, goal, nodes) over src/agentic/dag.py DAG.snapshot"]
    LEARN --> MEM2["src/memory/memory.py Memory.record_episodic, remember, promote_to_ltm via src/memory/experience.py and src/memory/retention.py"]
    MEM2 --> STORE["src/memory/stores.py make_store, SQLiteFaissStore, QdrantStore, InMemoryStore with embeddings from src/memory/embedder.py"]
    MEM2 --> GOV["src/agentic/governor.py Governor.record and src/agentic/budgets.py budget accounting"]
    GOV --> RPT["src/agentic/run_types.py RunReport handed to main() by src/system/main.py"]
    LIVE -.->|"adopted capability usable in this and later runs"| PLUG["src/capabilities/plugins.py preflight_plugin, scan_plugin, adoption_gate, ask_plugin_approval, commit_plugin, PluginRegistry.load_all and call"]
    PLUG --> AGATE
    PLUG --> LIFE2["src/capabilities/skill_lifecycle.py LifecycleStore state entry for candidate, validated, trusted skills"]
    LC["Idle maintenance: src/agentic/learn_cycle.py run_learn_cycle over the skill library"] -.-> LIFE2
    LC -.-> STEP
    STORE -.-> ADAPT
    LC -.-> GOV
```

## How it works

The entry point is `src/system/main.py`. It parses arguments with `src/system/cli_parser.py`, loads `Config` from the environment and `.env`, and then uses `src/system/runtime.py` to assemble every collaborator a run needs: an `ApprovalGate` (`_cli_gate`), a `Governor` for file-based caps, a lazily constructed `Memory` (`_make_governor`, `_make_memory`), a `Sandbox` (`_run_sandbox`), and a researcher when network access is available. Routing (`src/interface/surfaces.py`, `src/system/model_router.py`, `src/agentic/semantic_router.py`, `src/agentic/clef_router.py`) decides which mode the run takes, and the one place that sequences everything is `GoalRunner.run` in `src/agentic/loop.py`, which mixes in the interview, planning, execution, dispatch, run-support, and finalization mixins.

Mode selection comes first. Plan mode goes straight to planning; Ask mode runs `InterviewRunner`, which asks in chat, records exchanges, and fills a `Spec` that `Spec.verify` checks before it is saved as a sheet; an attached spec sheet skips interviewing altogether. Planning turns the verified goal into `Plan`/`Step` objects, optionally enriched by `Researcher.research` (facts tied to `Source` excerpts) and then folded back through `_research_and_replan`, so research can loop planning rather than append prose. Model turns go through `ModelClient.chat_response`, so every stage shares one interface.

Before a single step runs, `DAG.validate_strict` and `topological_order` fix the order of work, and `DAGExecutor` either starts fresh or resumes from checkpoints keyed by node for a `run_id`. Each step executes through `Sandbox.run` (isolated backend, resource limits, loud failure when isolation is unavailable) or through `ToolRegistry.call` for direct sandbox tools. Verification is code-first: `verify_plan` inspects deliverables and criteria, and when something fails the planner is called again with failure context, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` — that repair arrow is the main cycle in the system.

Only after verification passes does the human enter: `ApprovalGate.ask` returns a `Decision` that fails closed on timeout, approving either the pending live action or nothing. Live execution runs and verifies again; because the plan is checked with `plan_is_reversible`, a failed live run rolls back file versions instead of guessing. Finally, `run_finalization.py` writes the run off: `DagStore.learn` persists the DAG for later adaptation via `adapt_experience`, `Memory.record_episodic` plus `promote_to_ltm` store the episode in whichever store `make_store` selected, and `Governor.record` updates call and token caps. Plugins and skills sit alongside this loop — `preflight_plugin`, `scan_plugin`, and `adoption_gate` feed the same approval gate, and `LifecycleStore` tracks the candidate → validated → trusted states, with `run_learn_cycle` doing idle consolidation against the sandbox and the governor.