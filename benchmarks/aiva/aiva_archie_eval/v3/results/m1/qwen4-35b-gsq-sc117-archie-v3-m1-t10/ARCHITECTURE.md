# Architecture

This document describes Aidon's goal-execution flow at commit `5ecbbdec`, based only on the pinned snapshot (README, `src/` layout, and the signatures of the flow-critical files). Aidon takes one goal in plain language and turns it into a verified run: understand or interview the goal into a specification, recall past work, build a plan or DAG, execute it in an isolated sandbox, verify the deliverables by code, ask a human before anything live, then learn from the run.

## Diagram

```mermaid
flowchart TD
    U["User goal typed in chat, WhatsApp, Slack, or on the command line"] --> MAIN["src/system/main.py :: main"]
    MAIN --> CFG["src/system/config.py :: Config.load"]
    CFG --> CLI{"cli goal or webui"}
    CLI -->|"--cli or goal"| MC["src/system/model_client.py :: MetaModelAPIClient.client_for_config"]
    CLI -->|"webui"| WEB["src/system/cli_webui.py :: run_webui"]
    WEB --> MAIN

    MC --> RT["src/system/runtime.py :: _make_memory, _make_governor, _make_web_researcher, _run_sandbox, _cli_gate"]
    RT --> MEM["src/memory/memory.py :: Memory with stores.make_store"]
    MEM --> STORE{"which vector backend"}
    STORE -->|"sqlite-faiss preferred"| SFA["src/memory/stores.py :: SQLiteFaissStore"]
    STORE -->|"qdrant fallback"| QDR["src/memory/stores.py :: QdrantStore"]
    STORE -->|"no vector index"| SQL["src/memory/stores.py :: SQLiteStore"]

    SFA --> RUN
    QDR --> RUN
    SQL --> RUN

    RUN["src/system/main.py builds GoalRunner"] --> GOV["src/agentic/governor.py :: Governor.check"]
    GOV --> GATE{"caps, calls, tokens, or learns exceeded"}
    GATE -->|"over cap, fail closed"| END2["src/system/main.py :: format_run_stats stops the run"]
    GOV -->|"within cap"| RSH["src/agentic/resume.py :: resume"]
    RSH --> RES{"resume_plan or resume_interview present"}
    RES -->|"yes"| GR
    RES -->|"no"| MODE

    MODE{"mode"} -->|"Ask mode"| IV["src/agentic/interview.py :: InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| LS["src/agentic/interview.py :: load_attached_spec"]
    MODE -->|"Execute mode straight through"| RC["src/agentic/research.py :: Researcher.research produces ResearchReport"]
    MODE -->|"Plan mode, the default"| RC
    IV --> SPQ{"spec verified"}
    SPQ -->|"missing details, ask again"| IV
    SPQ -->|"verified"| SP["src/agentic/spec.py :: Spec.verify"]
    LS --> SP
    SP --> GR

    RC --> GR["src/agentic/loop.py :: GoalRunner.run"]
    GR --> RECALL["src/memory/memory.py :: Memory.recall_both over episodes and knowledge"]
    RECALL --> EXP["src/memory/experience.py :: past experiences and saved DAGs"]
    EXP --> REUSE{"similar remembered workflow"}
    REUSE -->|"yes"| ADAPT["src/agentic/adapt.py :: adapt_experience and src/agentic/dag.py :: DAG.adapt_dag"]
    REUSE -->|"no"| PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
    ADAPT --> JOIN{"more than one candidate DAG"}
    JOIN -->|"yes"| COMB["src/agentic/dag.py :: combine_dags and DAGNode.join step"]
    JOIN -->|"no"| DAGB["src/agentic/dag.py :: DAG.validate and topological_order"]
    COMB --> COMPOS["src/agentic/loop.py :: _composed_plan and _propose_join_step"]
    COMPOS --> DAGB
    PLAN --> DAGB

    DAGB --> RRP["src/agentic/planning.py :: _research_and_replan"]
    RRP --> RRD{"replanning needed, MAX_REPLANS"}
    RRD -->|"yes, replan"| PLAN
    RRD -->|"no"| EXEC["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]

    EXEC --> SANDBOX["src/capabilities/sandbox.py :: Sandbox.run"]
    SANDBOX --> TOOL["src/capabilities/tools.py :: ToolRegistry.call"]
    TOOL --> PLUG{"plugin or adopted tool needed"}
    PLUG -->|"yes"| PG["src/capabilities/plugin_generation.py and plugin_scan.py"]
    PG --> PH{"preflight and security_scan pass"}
    PH -->|"no"| REJ["plugin is not adopted"]
    PH -->|"yes"| PR["src/interface/approval.py :: ApprovalGate.ask then commit_plugin"]
    PR --> TK["src/capabilities/skill_lifecycle.py :: LifecycleStore.record_success"]
    TK --> DAGX
    PLUG -->|"no"| SK["trusted skill text from PluginRegistry.skill_texts"]
    SK --> DAGX["src/agentic/dag_executor.py :: DAGExecutor.execute or execute_parallel"]

    DAGX --> CHECK{"step result"}
    CHECK -->|"transient error"| RESUME["src/agentic/dag_executor.py :: DAGExecutor.resume from checkpoints"]
    RESUME --> DAGX
    CHECK -->|"failed, MAX_ATTEMPTS not reached"| REPAIR["src/capabilities/repair.py and src/agentic/clef_recovery.py repair only the failed step"]
    REPAIR --> DAGX
    CHECK -->|"failed, attempts exhausted"| PLNREP{"plan repair, MAX_PLAN_REPAIRS"}
    PLNREP -->|"yes"| PLAN
    CHECK -->|"steps ok"| VERIFY["src/agentic/verify.py :: verify_plan and check_criterion"]

    VERIFY --> MV{"model verifier or critic enabled"}
    MV -->|"yes"| SEC["src/agentic/verifier_model.py and src/agentic/critic.py second opinion"]
    SEC --> VRES{"verification result"}
    MV -->|"no, code evidence only"| VRES
    VRES -->|"criteria unmet"| REPAIR
    VRES -->|"criteria met"| APPR["src/interface/approval.py :: ApprovalGate.ask before live action"]

    APPR --> AD{"human Decision"}
    AD -->|"timeout, fails closed"| END2
    AD -->|"reject"| END2
    AD -->|"approve"| LIVE["src/capabilities/execution.py and src/agentic/plan_execution.py execute only what was approved"]
    LIVE --> LR{"live result"}
    LR -->|"failed and plan_is_reversible"| RB["rollback"]
    RB --> END2
    LR -->|"ok or not reversible"| FIN["src/agentic/run_finalization.py and src/capabilities/outbox.py"]

    FIN --> LEARN["src/memory/memory.py :: record_episodic and promote_to_ltm"]
    LEARN --> DSTORE["src/agentic/dag_store.py :: DagStore.learn"]
    DSTORE --> LC["src/capabilities/skill_lifecycle.py :: LifecycleStore.record_success or record_failure"]
    LC --> GOVR["src/agentic/governor.py :: Governor.record"]
    GOVR --> REPORT["RunReport from src/agentic/run_types.py returned to main"]
    REPORT --> OUT["src/system/main.py :: format_run_stats"]
    REPORT -->|"next similar goal"| RECALL

    LEARN -.->|"idle cycle"| LCN["src/agentic/learn_cycle.py :: run_learn_cycle"]
    LCN -.-> LC
```

## How it works

A single entry point, `src/system/main.py`, loads configuration, chooses between the command line and the WebUI, and builds the model client. The rest of the run is assembled by `src/system/runtime.py`: memory, governor, web researcher, sandbox, and approval gate. `GoalRunner.run(goal, spec, research_report, live_actions)` is where the actual work happens.

Before the loop begins, `Governor.check` enforces the file-based caps on calls, tokens, and learns, failing closed. Memory is created once and is lazy, with `make_store` selecting SQLite plus FAISS, falling back to Qdrant, then plain SQLite.

The `mode` argument decides how the goal becomes a specification. Ask mode runs `InterviewRunner.start_from_message`, looping until the answers fill the template, and then `Spec.verify` confirms it. An attached spec sheet can be loaded directly, or Execute mode can run straight through to research and planning.

Recall happens before planning. `Memory.recall_both` returns past episodes and knowledge; a remembered workflow is instantiated by `adapt_experience` and `DAG.adapt_dag`, several candidate DAGs are combined, and otherwise `PlanningMixin._plan` builds a fresh plan. Every DAG passes `validate` and `topological_order`, and `_research_and_replan` can send the flow back into planning up to `MAX_REPLANS`.

Execution runs inside `Sandbox.run`, with `ToolRegistry.call` dispatching tools and plugins going through preflight, pattern scanning, and an `ApprovalGate.ask` before adoption, while only trusted skills enter planning. `DAGExecutor` runs steps with checkpoints, so a transient error resumes rather than restarting, and a failed step is repaired in place up to `MAX_ATTEMPTS`. Unmet criteria are the only trigger for a plan-level repair, bounded by `MAX_PLAN_REPAIRS`.

`verify_plan` and `check_criterion` judge results by code, with an optional model verifier or critic. Only when verification passes does `ApprovalGate.ask` present the live action; the gate fails closed on timeout and on rejection. Approved steps run through `plan_execution` and `execution`, and rollback applies when the plan is reversible.

Completion is not the end. `run_finalization` and `outbox` deliver results, `Memory` promotes the episode to long-term memory, `DagStore.learn` persists the DAG for the next similar goal, `LifecycleStore` updates skill state, and `Governor.record` closes the budget window. `run_learn_cycle` performs the same consolidation while idle.