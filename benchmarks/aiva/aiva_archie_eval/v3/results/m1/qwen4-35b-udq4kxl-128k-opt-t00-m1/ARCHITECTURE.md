# Architecture

Aidon's goal execution is a single pipeline that starts at the command line and ends in a persisted, reusable workflow. This document describes that pipeline using only the components present in the pinned snapshot.

## Diagram

```mermaid
flowchart TD
    U["User goal in chat, WhatsApp, Slack, or on the CLI"] --> MAIN["src/system/main.py: main(argv)"]
    MAIN --> CFG["src/system/config.py: Config.load"]
    MAIN --> RT["src/system/runtime.py: _make_memory, _make_governor, _run_sandbox, _make_web_researcher, _cli_gate"]
    CFG --> MC["src/system/model_client.py: MetaModelAPIClient.client_for_config"]
    RT --> MEM["src/memory/memory.py: Memory"]
    MEM --> STORE["src/memory/stores.py: make_store"]
    STORE --> SQF["SQLiteFaissStore"]
    STORE --> QDR["QdrantStore"]
    STORE --> SQL["SQLiteStore"]
    RT --> GOV["src/agentic/governor.py: Governor"]
    RT --> GATE["src/interface/approval.py: ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox"]
    RT --> RES["src/agentic/research.py: Researcher"]
    MAIN --> GR["src/agentic/loop.py: GoalRunner.run(goal, spec, research_report, live_actions)"]
    GR --> MODE{"mode: Plan, Ask, or Execute"}
    MODE -->|"Ask"| IV["src/agentic/interview.py: InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| LSPEC["src/agentic/interview.py: InterviewRunner.load_attached_spec"]
    IV --> SPEC["src/agentic/spec.py: Spec.verify and spec_sheet"]
    LSPEC --> SPEC
    MODE -->|"Plan or Execute"| RECALL["src/agentic/planning.py: PlanningMixin._memory_context"]
    SPEC --> RECALL
    RECALL --> MREC["src/memory/memory.py: Memory.recall_both"]
    MREC --> HYB["src/memory/stores.py: _hybrid_search"]
    RECALL --> PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    PLAN --> DAG["src/agentic/dag.py: DAG.to_plan_steps and DAG.validate"]
    DAG --> NEEDS{"research needed"}
    NEEDS -->|"yes"| RESR["src/agentic/research.py: Researcher.research"]
    RESR --> REPLAN["src/agentic/planning.py: PlanningMixin._research_and_replan"]
    REPLAN --> REPLANQ{"replan budget left, MAX_REPLANS"}
    REPLANQ -->|"yes"| PLAN
    REPLANQ -->|"no"| EXEC
    NEEDS -->|"no"| EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    EXEC --> DAGX["src/agentic/dag_executor.py: DAGExecutor.execute or execute_parallel"]
    DAGX --> CKPT{"checkpoint already stored for node"}
    CKPT -->|"yes"| RESUME["src/agentic/dag_executor.py: DAGExecutor.resume"]
    CKPT -->|"no"| NODE["run_node callback supplied to DAGExecutor"]
    RESUME --> NODE
    NODE --> TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    NODE --> PLUG["src/capabilities/plugins.py: PluginRegistry.call"]
    TOOLS --> SBX
    PLUG --> SBX
    SBX --> SRES["src/capabilities/sandbox.py: SandboxResult"]
    SRES --> VERIFY["src/agentic/verify.py: verify_plan"]
    VERIFY --> CRIT["src/agentic/verify.py: check_criterion, budget_currency_criteria, requested_exact_content_criteria"]
    VERIFY --> VDEC{"all criteria met"}
    VDEC -->|"no"| REPAIR{"repair budget left, MAX_PLAN_REPAIRS and MAX_ATTEMPTS"}
    REPAIR -->|"yes"| PLAN
    REPAIR -->|"no"| FAILED["RunReport: failed"]
    VDEC -->|"yes"| APPROVE["src/interface/approval.py: ApprovalGate.ask"]
    APPROVE --> DEC{"Decision"}
    DEC -->|"reject or timeout, fail closed"| FAILED
    DEC -->|"approve"| LIVE["live execution of approved actions through Sandbox with execution_backend"]
    LIVE --> LVERIFY{"post-live verification"}
    LVERIFY -->|"fail"| ROLL["rollback, gated by plan_is_reversible"]
    LVERIFY -->|"pass"| LEARN["src/agentic/dag_store.py: DagStore.learn"]
    ROLL --> LEARN
    LEARN --> MWRITE["src/memory/memory.py: Memory.record_episodic and promote_to_ltm"]
    LEARN --> LIFE["src/capabilities/skill_lifecycle.py: LifecycleStore.record_success and record_failure"]
    LEARN --> GREC["src/agentic/governor.py: Governor.record"]
    MWRITE --> NEXT["next similar goal"]
    NEXT --> ADAPT["src/agentic/adapt.py: adapt_experience and src/agentic/dag.py: DAG.adapt_dag"]
    ADAPT --> PLAN
```

## How it works

**Entry and wiring.** `src/system/main.py` parses the command line with `cli_parser.build_parser`, loads `Config` from the environment and `.env`, and then uses `src/system/runtime.py` to build the run's collaborators: a lazily constructed `Memory`, a `Governor`, an `ApprovalGate` from `_cli_gate`, a `Sandbox` from `_run_sandbox`, and a `Researcher` from `_make_web_researcher`. Model access goes through `src/system/model_client.py`, where `MetaModelAPIClient.client_for_config` selects the HTTP or native client that `GoalRunner._chat` and `InterviewRunner._reply` call.

**Mode selection.** `GoalRunner.run(goal, spec, research_report, live_actions)` is the single entry into execution. In Ask mode, `InterviewRunner.start_from_message` conducts the interview and `Spec.verify` plus `spec_sheet` produce a verified specification; an attached spec sheet takes the `load_attached_spec` path into the same `Spec` object. Plan and Execute modes skip the interview.

**Recall, research, and planning.** `PlanningMixin._memory_context` queries `Memory.recall_both`, which is served by the hybrid dense/sparse ranking in `src/memory/stores.py` over whichever store `make_store` selected. `PlanningMixin._plan` turns the goal, spec, research context, and memory context into a plan, and `src/agentic/dag.py` exposes it as a validated DAG via `to_plan_steps`. If research is needed, `Researcher.research` returns a `ResearchReport` and `_research_and_replan` loops back into `_plan` until `MAX_REPLANS` is exhausted.

**Execution and verification.** `PlanRunMixin._execute_plan` drives `DAGExecutor`, which walks the DAG in topological order, stores per-node checkpoints so a crashed run can `resume`, and calls back into the runner for each node. Node work is dispatched through `ToolRegistry.call` or `PluginRegistry.call` and finally `Sandbox.run`, which returns a `SandboxResult`. `verify_plan` then checks deliverables against criteria with `check_criterion` and the derived budget, shopping-item, and exact-content criteria. Failed steps are repaired and re-run within `MAX_PLAN_REPAIRS` and `MAX_ATTEMPTS`; otherwise the run ends as failed.

**Approval, live action, and learning.** A passing plan reaches `ApprovalGate.ask`, which returns a `Decision`; rejection or timeout fails closed. Only approved actions run live, through the configured execution backend, and are verified again, with rollback gated by `plan_is_reversible`. Finally, `DagStore.learn` persists the DAG, `Memory.record_episodic` and `promote_to_ltm` persist the episode, `LifecycleStore` records skill successes and failures, and `Governor.record` books the run's calls, tokens, and learns. On a later similar goal, `adapt_experience` and `DAG.adapt_dag` feed the saved workflow back into planning, closing the loop.