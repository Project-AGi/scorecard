# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal - chat, WhatsApp, Slack or CLI"] --> M["src/system/main.py - main(argv)"]
    M --> CF["src/system/config.py - Config.load(home), workdir()"]
    CF --> RT["src/system/runtime.py - _make_memory, _make_governor, _cli_gate, _run_sandbox, make_deep_researcher, _network_available"]
    RT --> MC["src/system/model_client.py - ModelClient via MetaModelAPIClient.client_for_config"]
    RT --> SBX["src/capabilities/sandbox.py - Sandbox.run, isolated"]
    RT --> AG["src/interface/approval.py - ApprovalGate.ask, Decision"]
    RT --> MEM["src/memory/memory.py - Memory (via _LazyMemory)"]
    MEM --> ST["src/memory/stores.py - make_store: SQLite+FAISS / Qdrant / SQLite"]

    M --> GR["src/agentic/loop.py - GoalRunner.run(goal, spec, research_report, live_actions)"]
    GR --> WTM["loop.py - _chat_goal_with_memory"]
    WTM --> RECALL["memory.py - recall_both, conversation_context"]
    RECALL --> MC

    GR --> MODE{"Mode? - Plan default, Ask, Execute"}
    MODE -->|"Ask"| IV["src/agentic/interview.py - InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| LS["interview.py - load_attached_spec"]
    LS --> SP["src/agentic/spec.py - parse_spec_sheet, Spec"]
    MODE -->|"Execute"| GRP["loop.py - _composed_plan(goal)"]
    IV --> SPECV["spec.py - Spec.verify, _save_spec"]
    SPECV --> SP

    GR --> REUSE{"Recalled DAG or experience usable?"}
    REUSE -->|"yes"| AD["src/agentic/adapt.py - adapt_experience, instantiate_template"]
    AD --> DSM["src/agentic/dag_store.py - DagStore.get"]
    DSM --> JT["loop.py - _propose_join_step(goal, dags)"]
    JT --> CDG["src/agentic/dag.py - compose_dags, combine_dags"]
    REUSE -->|"no"| PL["src/agentic/planning.py - PlanningMixin._plan"]
    CDG --> PL

    PL --> RES["src/agentic/research.py - Researcher.research"]
    RES --> RR["src/agentic/planning.py - _research_and_replan"]
    RR --> RP{"Replan needed? - MAX_REPLANS"}
    RP -->|"yes"| PL
    RP -->|"no"| DAGV{"DAG.validate_strict"}
    DAGV -->|"invalid"| PL
    DAGV -->|"valid"| TPO["src/agentic/dag.py - topological_order, to_plan_steps"]
    TPO --> EX["src/agentic/plan_run.py - PlanRunMixin._execute_plan(goal, plan)"]

    EX --> GP{"Governor.check - budget ok?"}
    GP -->|"no"| RF["src/agentic/run_finalization.py - RunFinalizationMixin"]
    GP -->|"yes"| DX["src/agentic/dag_executor.py - DAGExecutor.execute / execute_parallel / resume"]
    DX --> SR{"Step result ok?"}
    SR -->|"no"| REP["src/capabilities/repair.py - repair failed step"]
    REP --> ALC{"Attempts remaining? - MAX_ATTEMPTS"}
    ALC -->|"yes"| DX
    ALC -->|"no"| MPR{"Plan repairs left? - MAX_PLAN_REPAIRS"}
    MPR -->|"yes"| PL
    SR -->|"yes"| TRI["src/agentic/capability_triage.py - capability triage"]
    TRI --> NEEDC{"Capability needed?"}
    NEEDC -->|"yes"| CI["src/agentic/capability_interview.py - CapabilityInterviewMixin"]
    CI --> PF["src/capabilities/plugins.py - preflight_plugin, scan_plugin"]
    PF --> PAGA["approval.py - ApprovalGate.ask(plug, answer)"]
    PAGA --> PAR{"Approved?"}
    PAR -->|"no"| DT["Tool unavailable - record failure"]
    PAR -->|"yes"| PC["plugins.py - ask_plugin_approval, commit_plugin"]
    PC --> PREG["src/capabilities/plugins.py - PluginRegistry.call, PluginRegistry.adopt"]
    LSC["src/capabilities/skill_lifecycle.py - LifecycleStore.record_learn"] --> LCG["src/agentic/learn_cycle.py - run_learn_cycle"]
    PREG --> TRX["src/capabilities/tools.py - ToolRegistry.call"]
    DT --> TRX
    PREG -.->|"trusted skill texts in plan prompts"| PL
    TRX --> SBR["sandbox.py - Sandbox.run"]
    SBR --> SBOK{"SandboxResult.ok?"}
    SBOK -->|"yes"| EVD["src/agentic/verify.py - verify_plan, check_criterion, read_deliverable"]
    SBOK -->|"no"| REP
    EVD --> MV{"Model second opinion? - _model_verifier_wanted"}
    MV -->|"yes"| VM["src/agentic/verifier_model.py"]
    MV -->|"no"| CR{"Critic wanted? - _critic_wanted"}
    VM --> CR
    CR -->|"yes"| CRQ["src/agentic/critic.py"]
    CRQ --> SDX{"verify_plan passed?"}
    VM --> SDX
    CR -->|"no"| SDX
    CDX{"step + criteria ok?"}
    SDX --> CDX
    CDX -->|"no"| MPR
    CDX -->|"yes"| STOP{"Live action needed?"}
    STOP -->|"no"| RF
    STOP -->|"yes"| CARD["approval.py - ApprovalGate.ask(kind, title, body) -> Decision"]
    CARD --> DEC{"Decision?"}
    DEC -->|"reject or timeout - fail closed"| RF
    DEC -->|"approve"| LIVE["Live execution of approved actions - GoalRunner execution_backend, _backend_name"]
    LIVE --> LV{"Live verify ok?"}
    LV -->|"no"| RBL["Rollback - plan_is_reversible, src/capabilities/repair.py"]
    RBL --> RF
    LV -->|"yes"| RF
    RF --> EXR["src/memory/experience.py - dag_similarity_threshold, goal_shape_for"]
    RF --> DSLEARN["dag_store.py - DagStore.learn(goal, nodes)"]
    RF --> STATS["src/agentic/loop.py - format_run_stats, src/agentic/trace.py trace"]
    EXR -.->|"next similar goal"| REUSE
```

## How it works

A run begins at the CLI entry point `src/system/main.py`, which loads `Config` and then asks `src/system/runtime.py` to build everything the run needs: the `ModelClient`, an isolated `Sandbox` for this run's workdir, an `ApprovalGate` for human decisions, a lazily constructed `Memory`, a `Governor` for caps, and a web researcher. `Memory` sits on top of `src/memory/stores.py`, whose `make_store` picks SQLite+FAISS, Qdrant, or plain SQLite depending on what is configured or already present.

From there the goal enters `GoalRunner.run` in `src/agentic/loop.py`. The object is assembled from mixins — `CapabilityInterviewMixin`, `PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunSupportMixin`, `RunFinalizationMixin` — which is why the goal loop reads as a sequence of small, individually testable phases rather than one large function. Conversation recall via `Memory.recall_both` and `conversation_context` happens before planning, and saved workflows can be adapted instead of re-planned: `src/agentic/adapt.py` generalizes and reinstantiates a recalled DAG, `DagStore` supplies it, and `compose_dags` / `combine_dags` join several DAGs at a proposed step.

Ask mode routes through `InterviewRunner` in `src/agentic/interview.py`, or an attached spec sheet is parsed, and in both cases `Spec.verify` in `src/agentic/spec.py` must pass before the spec is saved. Planning (`PlanningMixin._plan`, `src/agentic/planning.py`) produces a DAG, is checked by `validate_strict`, and can be re-planned after `Researcher.research` returns source excerpts up to `MAX_REPLANS`. Execution is coordinated by `PlanRunMixin._execute_plan`, ordered topologically and run by `DAGExecutor`, which checkpoints per node so it can resume. Failures loop through repair and verification: a step gets at most `MAX_ATTEMPTS` attempts inside the `Sandbox`, and plan-level retries are bounded by `MAX_PLAN_REPAIRS`. Verification is evidence-based in `src/agentic/verify.py`, with an optional model second opinion and optional critic.

Nothing consequential goes live without a human: `ApprovalGate.ask` returns a `Decision`, and it fails closed on timeout, rejection, or a negative live verification (rollback when `plan_is_reversible` allows). `RunFinalizationMixin` then persists the learned DAG, experience, and run statistics through `DagStore.learn` and `src/memory/experience.py`, so the next similar goal can reuse and adapt instead of re-planning. Parallel to that, `Governor.check` caps calls, tokens, and learns per conversation, `src/capabilities/plugins.py` gates capability growth behind sandbox preflight, `scan_plugin`, and the same approval gate, and `src/agentic/learn_cycle.py` runs an idle improvement pass over the skill library.