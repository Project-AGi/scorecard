# Architecture

Aidon is a single goal-execution pipeline: a plain-language goal enters at `src/system/main.py`, `Config.load` supplies the run's settings, and `src/system/runtime.py` builds the pieces the run needs — a `Memory`, a `Governor`, a `Sandbox`, and an `ApprovalGate` — before handing control to `GoalRunner.run` in `src/agentic/loop.py`.

`GoalRunner` first resolves how the goal is expressed. Plan mode is the default and goes straight to research and planning. Ask mode runs `InterviewRunner`, which asks questions in chat and produces a `Spec` that is verified by `Spec.verify` before planning. An attached spec sheet is parsed by `Spec.parse_spec_sheet`. Research is done by `Researcher.research`, which returns a `ResearchReport` of facts with sources rather than model assertions, and `Memory.recall_both` / `conversation_context` supply prior episodes and knowledge.

`PlanningMixin._plan` turns the goal, spec, research context, and trusted skill text into a plan, which `src/agentic/dag.py` validates, topologically orders, and converts into steps. `_research_and_replan` can loop back to research up to `MAX_REPLANS`. `PlanRunMixin._execute_plan` then drives `DAGExecutor`, which runs nodes through `Sandbox.run` or `ToolRegistry.call`, checkpoints each node so a crashed run can `resume`, and hands results to `verify_plan`. Failed steps are repaired inside `plan_run.py` for at most `MAX_ATTEMPTS` (3) attempts, looping back into execution.

Only after verification does `ApprovalGate.ask` present one decision card; it fails closed on timeout, and a rejection stops the run with a `RunReport`. Approval means live execution of the approved actions only, re-verified by `verify_plan`, with rollback when the plan is reversible. Finally the run learns: `DagStore.learn` saves the DAG, `Memory.record_episodic` persists the episode, `Governor.record` books the budget, and `LifecycleStore` records skill successes or failures. On the next similar goal, `adapt_experience` and `DAG.adapt_dag` recall and adapt that workflow instead of replanning from scratch.

# Diagram

```mermaid
flowchart TD
    U["User goal — chat, CLI, WhatsApp or Slack"]

    subgraph ENTRY["Entry and runtime construction"]
        M["src/system/main.py — main(argv)"]
        CFG["src/system/config.py — Config.load"]
        RT["src/system/runtime.py — _make_memory, _make_governor, _run_sandbox, _cli_gate"]
        MEM["src/memory/memory.py — Memory.recall_both, conversation_context"]
        ST["src/memory/stores.py — make_store: SQLiteFaissStore, QdrantStore, SQLiteStore, InMemoryStore"]
        GOV["src/agentic/governor.py — Governor.check"]
        SBX["src/capabilities/sandbox.py — Sandbox.run, Sandbox.isolated"]
        GATE["src/interface/approval.py — ApprovalGate.ask"]
        MC["src/system/model_client.py — ModelClient.chat_response"]
    end

    subgraph AGENTIC["Goal loop"]
        GR["src/agentic/loop.py — GoalRunner.run(goal, spec, research_report, live_actions)"]
        MODE{"Mode?"}
        IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
        SPEC["src/agentic/spec.py — Spec.verify, Spec.parse_spec_sheet"]
        RES["src/agentic/research.py — Researcher.research → ResearchReport"]
        PLAN["src/agentic/planning.py — PlanningMixin._plan"]
        DAG["src/agentic/dag.py — DAG.validate, topological_order, to_plan_steps"]
        REPLAN{"src/agentic/planning.py — _research_and_replan, up to MAX_REPLANS"}
        RUN["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
        EXEC["src/agentic/dag_executor.py — DAGExecutor.execute, execute_parallel, resume"]
        STEP{"Step needs a tool or a command?"}
        TOOLS["src/capabilities/tools.py — ToolRegistry.call"]
        VER["src/agentic/verify.py — verify_plan(workdir, deliverables, criteria)"]
        PASS{"All criteria met?"}
        FIX["src/agentic/plan_run.py — repair failed step, up to MAX_ATTEMPTS = 3"]
        DEC{"ApprovalGate Decision — approve, reject, or fail closed on timeout"}
        LIVE["Live execution — approved actions only, via Sandbox execution_backend"]
        VER2["src/agentic/verify.py — verify_plan after live execution"]
        REV{"plan_is_reversible and live verification failed?"}
        RB["Rollback of the live action"]
        STOP["src/agentic/run_types.py — RunReport, run stopped"]
        REPORT["src/agentic/run_types.py — RunReport, format_run_stats"]
    end

    subgraph LEARN["Learning and capability growth"]
        LEARN1["src/agentic/dag_store.py — DagStore.learn(goal, nodes)"]
        MEMREC["src/memory/memory.py — Memory.record_episodic, record"]
        GOVREC["src/agentic/governor.py — Governor.record"]
        LCY["src/agentic/learn_cycle.py — run_learn_cycle"]
        LC["src/capabilities/skill_lifecycle.py — LifecycleStore.record_success, record_failure, governor_check"]
        ADAPT["src/agentic/adapt.py — adapt_experience"]
        ADAPTDAG["src/agentic/dag.py — DAG.adapt_dag, dag_from_experience"]
        NEXT{"Next similar goal?"}
        PF["src/capabilities/plugins.py — preflight_plugin, scan_plugin"]
        PAG{"Human approves the plugin?"}
        COMMIT["src/capabilities/plugins.py — commit_plugin → PluginRegistry"]
    end

    U --> M
    M --> CFG
    M --> RT
    RT --> MEM
    MEM --> ST
    RT --> GOV
    RT --> SBX
    RT --> GATE
    M --> GR
    GR --> MC
    GR --> MEM
    GR --> GOV
    GR --> SBX
    GR --> GATE
    GR --> MODE

    MODE -->|"Ask"| IV
    MODE -->|"attached spec sheet"| SPEC
    MODE -->|"Plan (default)"| RES
    MODE -->|"Execute"| RUN
    IV --> SPEC
    SPEC --> RES
    MC --> IV
    MC --> PLAN

    RES --> PLAN
    MEM --> PLAN
    PLAN --> DAG
    DAG --> REPLAN
    REPLAN -->|"replan"| RES
    REPLAN -->|"plan accepted"| RUN

    RUN --> EXEC
    EXEC --> STEP
    STEP -->|"tool"| TOOLS
    STEP -->|"command"| SBX
    TOOLS --> SBX
    TOOLS -->|"new capability needed"| PF
    PF --> PAG
    PAG -->|"approved"| COMMIT
    PAG -->|"rejected"| TOOLS
    COMMIT --> TOOLS
    COMMIT --> LC
    EXEC --> VER

    VER --> PASS
    PASS -->|"failed step"| FIX
    FIX --> EXEC
    PASS -->|"all met"| DEC
    DEC -->|"reject or timeout"| STOP
    DEC -->|"approve"| LIVE
    LIVE --> SBX
    LIVE --> VER2
    VER2 --> REV
    REV -->|"yes"| RB
    REV -->|"no"| LEARN1
    RB --> REPORT
    LEARN1 --> MEMREC
    MEMREC --> GOVREC
    GOVREC --> REPORT
    MEMREC --> LCY
    LCY --> LC
    REPORT --> NEXT
    NEXT -->|"yes"| ADAPT
    ADAPT --> ADAPTDAG
    ADAPTDAG --> PLAN
    NEXT -->|"no"| DONE["Goal complete"]
```

# How it works

The architecture is one loop with three safety seams. The first seam is *evidence*: research produces sourced facts, planning produces a validated DAG, and `verify_plan` checks deliverables by reading them from the workdir rather than trusting the model's claim. The second seam is *isolation*: every step runs through `Sandbox`, which reports loudly when isolation is unavailable, and `DAGExecutor` checkpoints each node so a crash resumes instead of restarting. The third seam is *consent*: `ApprovalGate.ask` sits between verification and live execution, fails closed on timeout, and only approved actions run live.

Two cycles make the system improve rather than repeat. The inner cycle is repair — a failed step loops back through `plan_run.py` up to `MAX_ATTEMPTS`. The outer cycle is learning — `DagStore.learn` and `Memory.record_episodic` persist the DAG and the episode, and `adapt_experience` plus `DAG.adapt_dag` recall and adapt that workflow for the next similar goal, so planning work is reused instead of redone. Capability growth runs alongside: a plugin is scanned, sandbox-tested, adopted only on human approval, and tracked through `LifecycleStore`, so only trusted skills reach plan prompts. `Governor` caps calls, tokens, and learns per conversation and fails closed, keeping the whole loop bounded.