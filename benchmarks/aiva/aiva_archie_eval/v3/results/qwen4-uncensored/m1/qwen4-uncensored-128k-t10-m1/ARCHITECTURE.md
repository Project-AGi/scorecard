# Architecture

Aidon executes a goal by turning a sentence from a person into a verified artifact set. `src/system/main.py` is the single entry point; it reads `Config`, builds the model client, the memory stack, the sandbox, the approval gate, and the researcher through `src/system/runtime.py`, and hands control to `GoalRunner` in `src/agentic/loop.py`. The whole run is bookkept by `Plan`, `Step`, and `RunReport` from `src/agentic/run_types.py`, so every phase writes results into one report the user eventually sees.

## Diagram

```mermaid
flowchart TD
    G["Goal in plain language — WebUI or chat, WhatsApp, Slack, or CLI"]
    MAIN["src/system/main.py"]
    CFG["src/system/config.py — Config.load / ensure_home"]
    RT["src/system/runtime.py — _make_memory, _make_governor, _run_sandbox, _make_web_researcher"]
    MODEL["src/system/model_client.py — chat / chat_response"]
    MODE{"Mode: plan, ask, spec sheet, or execute?"}
    INTERVIEW["src/agentic/interview.py — InterviewRunner"]
    GATE["src/interface/approval.py — ApprovalGate.ask → Decision"]
    SPEC["src/agentic/spec.py — Spec.verify"]
    SPECOK{"Spec verified — no placeholders left?"}
    GOV["src/agentic/governor.py — Governor.check / record"]
    EX["Execute mode — skip straight through"]
    RECALL["src/memory/memory.py — recall_both, conversation_context"]
    STORES["src/memory/stores.py — make_store: SQLite+FAISS or Qdrant"]
    EXPERIENCE["src/agentic/adapt.py — genome_similar / adapt_experience"]
    DAG["src/agentic/dag.py — DAG.adapt_dag / compose_dags / combine_dags"]
    RESEARCH["src/agentic/research.py — Researcher.research → ResearchReport + Sources"]
    PLAN["src/agentic/planning.py — PlanningMixin._plan, MAX_REPLANS"]
    DAGPLAN["src/agentic/dag.py — DAG.validate_strict, topological_order, to_plan_steps"]
    EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan"]
    DAGE["src/agentic/dag_executor.py — DAGExecutor.execute / resume (checkpoints)"]
    DISPATCH["src/agentic/tool_dispatch.py — ToolDispatchMixin"]
    REG["src/capabilities/tools.py — ToolRegistry.call"]
    PLUG["src/capabilities/plugins.py — PluginRegistry.call"]
    SANDBOX["src/capabilities/sandbox.py — Sandbox.run in isolated workdir"]
    VERIFY["src/agentic/verify.py — verify_plan, check_criterion, read_deliverable"]
    OK{"All steps passed and criteria met?"}
    LESSONS["src/agentic/planning.py — PlanningMixin._failure_lessons_note"]
    RETRY{"Attempts left — MAX_ATTEMPTS, MAX_PLAN_REPAIRS?"}
    STUCK["RunReport reports failure"]
    REJECTED["Rejection or gate timeout — fails closed"]
    LIVE["Live leg — execute only approved live_actions"]
    ROLL["Rollback via versioned writes"]
    REPORT["src/agentic/run_types.py — RunReport, format_run_stats"]
    LEARN["src/agentic/dag_store.py — DagStore.learn(goal, nodes)"]
    SKILLS["src/capabilities/skill_lifecycle.py — LifecycleStore.record_success / record_failure"]
    IDLE["src/agentic/learn_cycle.py — run_learn_cycle"]
    CYCLE{"Continue — more goals, triggers, or schedule?"}

    G --> MAIN --> CFG --> RT
    RT -->|"ModelClient"| MODEL
    RT -->|"Sandbox"| SANDBOX
    RT -->|"ApprovalGate"| GATE
    MAIN -->|"GoalRunner (resume_plan, conversation_thread_id)"| MODE
    MODE -->|"ask"| INTERVIEW
    MODE -->|"attached spec sheet"| SPEC
    MODE -->|"plan (default)"| RECALL
    MODE -->|"execute"| EX
    INTERVIEW -->|"gate approve"| GATE
    INTERVIEW --> SPEC
    SPEC --> SPECOK
    SPECOK -->|"no — ask the next question"| INTERVIEW
    SPECOK -->|"yes — spec saved"| RECALL
    SPEC -.->|"spec passed to run"| PLAN
    EX --> EXEC
    RECALL --> STORES
    RECALL --> GOV
    RECALL --> EXPERIENCE
    EXPERIENCE --> DAG
    DAG -->|"recall, plan, or join step"| PLAN
    RECALL --> RESEARCH
    RESEARCH -->|"replan on new facts"| PLAN
    PLAN --> DAGPLAN
    PLAN --> EXEC
    DAGPLAN --> DAGE
    DAGE -->|"run node"| DISPATCH
    DISPATCH --> REG
    DISPATCH --> PLUG
    REG --> SANDBOX
    PLUG --> SANDBOX
    SANDBOX --> VERIFY
    VERIFY --> OK
    OK -->|"yes"| REPORT
    OK -->|"no — failure context + lessons"| LESSONS
    LESSONS --> RETRY
    RETRY -->|"yes — repair failed steps only"| PLAN
    RETRY -->|"no"| STUCK
    STUCK --> REPORT
    PLAN -->|"consequential action"| GATE
    GATE -->|"approved Decision"| LIVE
    GATE -->|"rejected or timed out"| REJECTED
    LIVE -->|"verify, rollback on failure"| ROLL
    ROLL --> REPORT
    LIVE --> REPORT
    REPORT --> LEARN
    REPORT --> SKILLS
    LEARN --> SKILLS
    SKILLS --> CYCLE
    CYCLE -->|"idle cycle over skill library"| IDLE --> SANDBOX
    CYCLE -->|"next goal"| MODE
```

## How it works

**Startup.** `main.py` loads `Config`, parses the command line, and calls the constructors in `runtime.py` so the same wiring serves the CLI, the WebUI, and the messaging surfaces: a `ModelClient` (HTTP, Ollama-native, or Meta Model API), a `Sandbox`, an `ApprovalGate`, a `Governor`, and lazily a `Memory`. `_network_available` decides whether the sandbox may reach the network, and `_run_sandbox` / `_run_workspace` pick the workdir.

**Mode and spec.** A goal can arrive in plan mode (the default), ask mode, as a spec sheet, or in execute mode. In ask mode `InterviewRunner` drives the conversation, gated by `ApprovalGate` for its approvals, until `Spec.verify` finds no unfilled placeholders; otherwise it asks another question.

**Recall before planning.** `Memory.recall_both` performs hybrid retrieval over the `SQLiteFaissStore` or `QdrantStore`, keeping the short-term conversation and matching prior experiences. A sufficiently similar genome is fed to `adapt_experience`, and the saved DAG is adapted, composed, or combined rather than replayed blindly — the loop's main token-saving path.

**Research and plan.** `Researcher.research` collects facts with real `Source` citations; when those facts change the plan, `PlanningMixin._research_and_replan` replans within `MAX_REPLANS`. `_plan` then produces steps with deliverables, acceptance criteria, and dependencies. The DAG is structurally validated, topologically ordered, and flattened into plan steps.

**Execute and verify.** `DAGExecutor` runs nodes checkpoint-by-checkpoint so a run can resume, dispatching each node through `ToolRegistry` or `PluginRegistry` into `Sandbox.run`, confined to an isolated workdir. `verify_plan` re-reads deliverables from disk and checks each criterion by code. Failures build a failure context, consult `_failure_lessons_note`, and replan only the failed steps within `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`; when attempts run out, the `RunReport` records the failure.

**Approve and go live.** Consequential actions stop at the `ApprovalGate` before anything ships, and execution continues only on an approved `Decision`; a rejection or a timeout fails closed. The live leg executes only the approved `live_actions`, and versioned writes allow a rollback if verification fails.

**Learn.** `RunReport`, `format_run_stats`, `DagStore.learn`, `LifecycleStore.record_success` / `record_failure`, and `Governor.record` persist the finished DAG and skill hygiene. An idle `run_learn_cycle` can still be launched over the skill library, and the next similar goal re-enters the flow at recall — the cycle that closes the architecture.