# Architecture

Aidon's goal-execution path is a single spine with a few well-marked branches. It starts at `src/system/main.py`, which parses the command line, loads `Config` from the Aidon home, and hands the goal to `GoalRunner` in `src/agentic/loop.py`. Before the loop runs, `src/system/runtime.py` builds the pieces the runner needs: a lazily constructed `Memory`, a file-based `Governor`, an `ApprovalGate` from `src/interface/approval.py`, a `Sandbox`, a web `Researcher`, and a network-availability probe. Model calls go through one `ModelClient` interface (`HttpModelClient`, `NativeModelClient`, or `MetaModelAPIClient`), so every phase — chat, planning, verification's optional second opinion — talks to the same seam.

The first branch is intake. Plan mode is the default and goes straight to planning. Ask mode runs `InterviewRunner.start_from_message`, asking questions until `Spec.verify()` in `src/agentic/spec.py` reports a complete specification, which is then saved. An attached spec sheet skips the interview through `load_attached_spec`.

`GoalRunner.run` then recalls before it plans: `Memory.recall_both` and `conversation_context` feed `PlanningMixin._memory_context`, and saved workflows are recalled and adapted rather than replayed blindly — `DAG.adapt_dag`, `adapt.adapt_experience`, `_composed_plan`, and `DAG.compose_dags`/`combine_dags` merge or join candidate DAGs. `PlanningMixin._plan` produces a `Plan` of steps with deliverables and acceptance criteria, and `_research_and_replan` loops back into `_plan` when research changes the picture, bounded by `MAX_REPLANS`.

Execution is owned by `PlanRunMixin._execute_plan`. Steps run through `ToolRegistry.call` for sandbox tools and `PluginRegistry.call` for adopted plugin tools, both landing in `Sandbox.run`; DAG-shaped work runs under `DAGExecutor`, which checkpoints each node so a crashed run can `resume`. `verify.verify_plan` checks deliverables by code, and only failed steps are repaired, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

The human gate is `ApprovalGate.ask`, which returns a `Decision` and fails closed on timeout. Approved work executes live, is verified again, and rolls back on failure. Finalization records the outcome: `DagStore.learn` persists the DAG, `Memory` stores the episode and can promote it to long-term memory, `LifecycleStore` moves skills along candidate → validated → trusted, and `Governor.record` closes the budget ledger. Off to the side, `run_learn_cycle` is an idle self-improvement pass over the skill library, not part of a run.

## Diagram

```mermaid
flowchart TD
    U(["User goal — chat, WhatsApp or Slack, or CLI"]) --> MAIN["src/system/main.py — main(argv)"]
    MAIN --> SURF{"Goal on the command line?"}
    SURF -- "no" --> WEB["cli_webui.run_webui — WebUI surface"]
    SURF -- "yes" --> CFG["src/system/config.py — Config.load(home)"]
    CFG --> RT["src/system/runtime.py — _make_memory, _make_governor, _cli_gate, _run_sandbox, _make_web_researcher, _network_available"]
    RT --> MEM["src/memory/memory.py — Memory (via _LazyMemory)"]
    RT --> GOV["src/agentic/governor.py — Governor"]
    RT --> GATE["src/interface/approval.py — ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py — Sandbox"]
    RT --> RES["src/agentic/research.py — Researcher"]
    RT --> MC["src/system/model_client.py — MetaModelAPIClient.client_for_config → ModelClient"]
    MEM --> STORE["src/memory/stores.py — make_store: SQLiteFaissStore, QdrantStore, SQLiteStore"]
    MC --> RUNNER["src/agentic/loop.py — GoalRunner"]
    GOV --> RUNNER
    GATE --> RUNNER
    SBX --> RUNNER
    RES --> RUNNER

    RUNNER --> MODE{"Mode?"}
    MODE -- "Ask mode" --> IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
    MODE -- "attached spec sheet" --> SHEET["src/agentic/interview.py — load_attached_spec"]
    MODE -- "Plan mode (default) or Execute mode" --> RUN

    IV --> SPEC["src/agentic/spec.py — Spec.verify()"]
    SPEC --> VERIFIED{"Spec verified?"}
    VERIFIED -- "no — ask again, up to max_questions" --> IV
    VERIFIED -- "yes" --> SAVE["src/agentic/interview.py — _save_spec"]
    SHEET --> RUN
    SAVE --> RUN["src/agentic/loop.py — GoalRunner.run(goal, spec, research_report, live_actions)"]

    RUN --> RECALL["src/memory/memory.py — recall_both, conversation_context"]
    RECALL --> ADAPT{"Saved workflow recalled for this goal?"}
    ADAPT -- "yes" --> DAGAD["src/agentic/dag.py — DAG.adapt_dag, dag_from_experience"]
    DAGAD --> ADAPT2["src/agentic/adapt.py — adapt_experience, instantiate_template"]
    ADAPT2 --> COMPOSE["src/agentic/loop.py — _composed_plan, _propose_join_step"]
    COMPOSE --> DAGJOIN["src/agentic/dag.py — compose_dags, combine_dags"]
    DAGJOIN --> PLAN
    ADAPT -- "no" --> PLAN["src/agentic/planning.py — PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)"]

    PLAN --> RESEARCH["src/agentic/research.py — Researcher.research(question, urls, claims)"]
    RESEARCH --> REPLAN["src/agentic/planning.py — PlanningMixin._research_and_replan"]
    REPLAN --> REPLANQ{"Replan needed?"}
    REPLANQ -- "yes, up to MAX_REPLANS" --> PLAN
    REPLANQ -- "no" --> EXEC["src/agentic/plan_run.py — PlanRunMixin._execute_plan(goal, plan)"]

    EXEC --> SHAPE{"Plan is a DAG?"}
    SHAPE -- "yes" --> DAGEX["src/agentic/dag_executor.py — DAGExecutor.execute / execute_parallel"]