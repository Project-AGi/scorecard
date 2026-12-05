# Architecture

Aidon is one goal in, one verified outcome out. The pinned snapshot centres the system on `src/system/main.py` → `src/agentic/loop.py`. `main()` loads `Config`, builds a `ModelClient` through `MetaModelAPIClient.client_for_config`, and assembles the collaborators the runner needs with the helpers in `src/system/runtime.py`: a Sandbox, a lazily built `Memory`, a `Governor`, an approval gate, and a web researcher. That is the whole bias of the design — a small entry point, a fat turntable of plumbing, then one `GoalRunner`.

## Intent, spec, and budget

The mode decides how much interviewing happens before planning. Plan mode drops straight into planning; Ask mode goes through `InterviewRunner.start_from_message` and keeps asking until `Spec.verify()` is satisfied; an attached spec sheet is parsed by `parse_spec_sheet` and loaded with `load_attached_spec`; Execute mode skips both. Before the loop spends anything, `Governor.check()` puts per-conversation caps on calls, tokens, and learns in force, and fails closed.

## Research, recall, plan

`PlanningMixin._memory_context` asks `Memory.recall_both`. `Memory` writes and reads points through a store from `stores.make_store` (SQLite+FAISS, Qdrant, or plain SQLite), with `Embedder` vectors and hybrid dense/sparse ranking. Memory feeds the spec and plan context; `Researcher.research` supplies only facts backed by a `Source`, escalating to `make_deep_researcher` for a broader sweep when the first pass is inconclusive.

`PlanningMixin._plan` produces `Plan`/`Step` objects, which `dag.py` validates, topologically orders, and converts with `to_plan_steps`. If `DagStore` holds a similar workflow (`dag_similarity_threshold`), `adapt_experience` generalises and re-instantiates it rather than re-planning from scratch.

## Execute, verify, repair

`PlanRunMixin._execute_plan` drives the order. `DAGExecutor.execute/execute_parallel` runs nodes with a `_checkpoint_key` per node, so an interrupted run resumes. Commands go through `Sandbox.run` into an isolated workdir, and `ToolRegistry.call` is the only surface the loop calls tools through. Evidence, not assertion: `verify_plan` and `check_criterion` inspect each deliverable, showing a model verifier only when asked. A failing step re-enters the sandbox with `failure_context` up to `MAX_ATTEMPTS` (3); exhausting the budget asks for one plan repair under `MAX_PLAN_REPAIRS`.

## Approve, live, learn

Only work with a real side effect pauses at `ApprovalGate.ask`, which returns a `Decision` and fails closed on timeout. Live execution runs the approved actions and verifies again, rolling back on failure. Finalisation records the episode (`record_episodic`, `promote_to_ltm`), saves the DAG (`DagStore.learn`), updates `LifecycleStore.record_success/record_failure`, books the `Governor.record` counts, and prints `format_run_stats`. The save is the cycle: the next similar goal recalls it and `adapt_dag` edits it instead of replanning. Tool and skill acquisition rides the same gate — a drafted plugin is sandbox-tested, `scan_plugin`ed, and `commit_plugin`ted only on human approval.

## Diagram

```mermaid
flowchart TD
    U["User goal — chat, WhatsApp/Slack, or CLI"] --> M["src/system/main.py — main(argv)"]
    M --> CFG["src/system/config.py — Config.load, Config.workdir, ensure_home"]
    M --> RT["src/system/runtime.py — _make_memory, _make_governor, _make_web_researcher, _run_sandbox, _run_workspace, _network_available, _cli_gate, _scheduled_gate"]
    CFG --> MC["src/system/model_client.py — MetaModelAPIClient.client_for_config(config), ModelClient.chat_stream"]
    RT --> SBX["src/capabilities/sandbox.py — Sandbox(workdir, backend, limits)"]
    RT --> MC

    MC --> MODE{"Mode?"}
    MODE -- "Ask mode" --> IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
    IV --> SV["src/agentic/spec.py — Spec.verify(), InterviewResult"]
    MODE -- "attached spec sheet" --> LS["src/agentic/interview.py — load_attached_spec + parse_spec_sheet"]
    LS --> SV
    MODE -- "Plan mode (no spec)" --> GV
    MODE -- "Execute mode" --> GV

    SV --> RUN["src/agentic/loop.py — GoalRunner.run(goal, spec, research_report, live_actions)"]
    RUN --> GV{"src/agentic/governor.py — Governor.check within call/token/learn caps?"}
    GV -- "over cap" --> STOP
    GV -- "within cap" --> MEMC["src/agentic/planning.py — PlanningMixin._memory_context"]
    MEMC --> MEM["src/memory/memory.py — Memory.recall_both (episodic + knowledge)"]
    MEM --> STORE["src/memory/stores.py — make_store: SQLiteFaissStore / QdrantStore / SQLiteStore, hybrid dense+sparse search"]
    STORE --> RS{"Web research needed?"}
    RS -- "no" --> PLAN
    RS -- "yes" --> RSH["src/agentic/research.py — Researcher.research → Source, ResearchReport"]
    RSH --> RSOK{"Sources confirm the claim?"}
    RSOK -- "yes" --> PLAN
    RSOK -- "no / deep mode" --> DPR["src/agentic/deep_research.py — make_deep_researcher broad sweep"]
    DPR --> PLAN

    SK["src/capabilities/plugins.py — PluginRegistry.skill_texts (trusted only) and tool_names"] --> PLAN
    PLAN["src/agentic/planning.py — PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full)"] --> DAGC{"src/agentic/dag_store.py — DagStore.get: similar saved workflow?"}
    DAGC -- "yes" --> ADPT["src/agentic/adapt.py — adapt_experience, then dag.py adapt_dag and compose_dags"]
    ADPT --> DLG
    DAGC -- "no" --> DLG["src/agentic/dag.py — DAG.validate_strict, topological_order, to_plan_steps"]
    DLG --> EX["src/agentic/plan_run.py — PlanRunMixin._execute_plan and loop.py run_re