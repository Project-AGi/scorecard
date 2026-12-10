# Architecture

Aidon is a single-goal autonomous agent: a user states a goal in plain language, and Aidon turns it into a verified, dependency-ordered plan, runs it in an isolated sandbox, asks a human to approve anything consequential, executes only what was approved, and then persists what it learned so the next similar goal can be adapted rather than re-planned. The architecture is a linear pipeline with two bounded loops (a repair loop and a reuse loop) and a human gate that fails closed.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language"] --> MAIN["src/system/main.py main(argv)"]
    MAIN --> CFG["src/system/config.py Config.load(home)"]
    MAIN --> WEBUI["src/interface/cli_webui.py run_webui"]
    CFG --> RT["src/system/runtime.py _make_memory, _make_governor, _make_web_researcher, _run_sandbox, _cli_gate"]
    RT --> MC["src/system/model_client.py MetaModelAPIClient.client_for_config(config)"]
    MAIN --> MODE{"Mode?"}
    MODE -->|"Ask"| IV["src/agentic/interview.py InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| AS["src/agentic/interview.py InterviewRunner.load_attached_spec"]
    MODE -->|"Plan default or Execute"| GR
    IV --> SPEC["src/agentic/spec.py Spec.verify"]
    AS --> SPEC
    SPEC -->|"verified spec saved by InterviewRunner._save_spec"| GR["src/agentic/loop.py GoalRunner.run(goal, spec, research_report, live_actions)"]
    GR --> MEM["src/memory/memory.py Memory.recall_both"]
    MEM -->|"experiences and knowledge"| PLAN
    GR --> RES["src/agentic/research.py Researcher.research"]
    RES --> REP["src/agentic/research.py ResearchReport"]
    REP -->|"research_context"| PLAN["src/agentic/planning.py PlanningMixin._plan"]
    PLAN --> DAG["src/agentic/dag.py DAG.validate and topological_order"]
    DAG -->|"to_plan_steps"| PE["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    DAG --> DE["src/agentic/dag_executor.py DAGExecutor.execute and resume"]
    PE --> TD["src/capabilities/tools.py ToolRegistry.call"]
    TD --> SB["src/capabilities/sandbox.py Sandbox.run"]
    DE --> SB
    SB --> RES_OK{"SandboxResult.ok()?"}
    RES_OK -->|"failed, attempts below MAX_ATTEMPTS"| FIX["src/capabilities/repair.py repair failed steps"]
    FIX -->|"failure_context, MAX_PLAN_REPAIRS and MAX_REPLANS"| PLAN
    RES_OK -->|"ok"| VP["src/agentic/verify.py verify_plan and check_criterion"]
    VP --> VER_OK{"Criteria met?"}
    VER_OK -->|"no"| FIX
    VER_OK -->|"yes"| GATE["src/interface/approval.py ApprovalGate.ask"]
    GATE --> DEC{"Decision?"}
    DEC -->|"timeout or reject, fail closed"| FIN
    DEC -->|"approve"| LIVE["live execution of approved actions, GoalRunner.run live_actions"]
    LIVE --> LIVE_OK{"Live step succeeded?"}
    LIVE_OK -->|"no"| RB["rollback on failure"]
    RB --> FIN
    LIVE_OK -->|"yes"| FIN["src/agentic/run_finalization.py RunFinalizationMixin"]
    FIN --> DS["src/agentic/dag_store.py DagStore.learn"]
    FIN --> MEMREC["src/memory/memory.py Memory.record_episodic"]
    FIN --> LCY["src/capabilities/skill_lifecycle.py LifecycleStore.record_success"]
    DS --> ADAPT["src/agentic/adapt.py adapt_experience"]
    ADAPT --> CD["src/agentic/dag.py compose_dags and combine_dags"]
    CD -->|"next similar goal"| PLAN
    GOV["src/agentic/governor.py Governor.check and record"] --> GR
    GR --> STATS["src/agentic/loop.py format_run_stats"]
```

## How it works

Everything starts in `src/system/main.py`, which parses arguments, loads `Config` from the Aidon home, and builds the runtime through `src/system/runtime.py`: the model client (`MetaModelAPIClient.client_for_config`), memory (`_make_memory`, wrapped lazily by `_LazyMemory`), the governor, the web researcher, the sandbox (`_run_sandbox` or `_run_workspace`), and the approval gate (`_cli_gate` for interactive runs, `_scheduled_gate` for unattended ones). The same entry point can hand off to `cli_webui.run_webui` for the browser surface.

The mode decision determines how the goal becomes a `Spec`. Ask mode runs `InterviewRunner.start_from_message`, which asks questions in chat until the gaps are filled; an attached spec sheet goes through `load_attached_spec` and `parse_spec_sheet`. Either way `Spec.verify` must pass before `InterviewRunner._save_spec` writes it, and only then does `GoalRunner.run` accept the goal.

Inside the goal loop, `PlanningMixin._plan` composes the plan from recalled memory (`Memory.recall_both`, via `_memory_context` and `_failure_lessons_note`), the verified spec, and a `ResearchReport` produced by `Researcher.research`, which keeps only facts that a fetched source excerpt supports. The result is a `DAG` that is validated, topologically ordered, and converted with `to_plan_steps`; `DAGExecutor` can run the same graph with crash-resume checkpoints. Steps execute through `ToolRegistry.call` into `Sandbox.run`, which reports a `SandboxResult`.

Failures are the only thing repaired: a failed step or an unmet criterion routes to repair and back into `_plan` with `failure_context`, bounded by `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and `MAX_REPLANS`. When verification passes, `ApprovalGate.ask` presents one decision card; a timeout or rejection fails closed and the run finalizes without live action. Approval releases only the approved live actions, and a failed live step triggers rollback.

Finalization persists the outcome: `DagStore.learn` stores the workflow, `Memory.record_episodic` records the episode, and `LifecycleStore.record_success` advances the skill's lifecycle state. On a later, similar goal, `adapt_experience` generalizes and reinstantiates the saved workflow and `compose_dags`/`combine_dags` merge it into the new plan, so planning work is reused instead of repeated. Throughout, `Governor.check` and `Governor.record` cap calls, tokens, and learns per conversation and fail closed, and `format_run_stats` reports what the run cost.