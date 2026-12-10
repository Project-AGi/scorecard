# Architecture

Aidon executes one goal end to end: it turns a plain-language request into a verified specification, researches it, plans it as a DAG of steps with deliverables and acceptance criteria, executes in a sandbox, verifies by code, asks a human to approve before anything goes live, then learns from the run. The whole flow is orchestrated by one object, `GoalRunner` in `src/agentic/loop.py`, which is built and wired by `src/system/main.py` with helpers from `src/system/runtime.py`.

## Diagram

```mermaid
flowchart TD
    U["User goal via chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main(argv)"]
    MAIN --> CLI["src/system/cli_parser.py - build_parser"]
    MAIN --> WEBUI["src/system/cli_webui.py - run_webui"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    MAIN --> RT["src/system/runtime.py - _run_workspace, _run_sandbox, _make_memory, _make_governor, _make_web_researcher, _cli_gate"]

    RT --> MC["src/system/model_client.py - MetaModelAPIClient.client_for_config"]
    RT --> SBX["src/capabilities/sandbox.py - Sandbox"]
    RT --> MEM["src/memory/memory.py - Memory via _LazyMemory"]
    RT --> GOV["src/agentic/governor.py - Governor"]
    RT --> GATE["src/interface/approval.py - ApprovalGate"]
    RT --> EXTRA["src/system/goal_tools.py - _goal_extra_tools"]

    MC --> GR["src/agentic/loop.py - GoalRunner"]
    SBX --> GR
    MEM --> GR
    GOV --> GR
    GATE --> GR
    EXTRA --> GR

    GR --> MODE{"mode: Plan, Ask, or Execute"}
    MODE -->|"Ask"| INT["src/agentic/interview.py - InterviewRunner.start_from_message"]
    INT --> SPEC["src/agentic/spec.py - Spec.verify and spec_sheet"]
    SPEC --> SPECQ{"Spec verified"}
    SPECQ -->|"missing details, ask again"| INT
    SPECQ -->|"verified"| RES["src/agentic/research.py - Researcher.research producing ResearchReport"]
    MODE -->|"Plan"| RES
    RES --> PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    PLAN --> DAG["src/agentic/dag.py - DAG nodes, dependencies, deliverables, criteria"]
    DAG --> RRP["src/agentic/planning.py - PlanningMixin._research_and_replan"]
    RRP --> REPLAN{"Replan within MAX_REPLANS"}
    REPLAN -->|"yes"| PLAN
    REPLAN -->|"no"| PRUN["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    MODE -->|"Execute"| PEXE["src/agentic/plan_execution.py - PlanExecutionMixin"]
    PEXE --> PRUN

    PRUN --> NEEDS{"Plan needs a new tool or skill"}
    NEEDS -->|"yes"| PREF["src/capabilities/plugins.py - preflight_plugin and scan_plugin"]
    PREF --> PADOPT{"Human approves adoption"}
    PADOPT -->|"yes"| COMMIT["src/capabilities/plugins.py - commit_plugin into PluginRegistry"]
    PADOPT -->|"no"| PRUN
    COMMIT --> LIFE["src/capabilities/skill_lifecycle.py - LifecycleStore.record_success and record_failure"]
    LIFE --> PRUN
    NEEDS -->|"no"| EXEC

    EXEC["src/capabilities/tools.py - ToolRegistry.call"] --> SBXRUN["src/capabilities/sandbox.py - Sandbox.run in isolated workdir"]
    SBXRUN --> VERIFY["src/agentic/verify.py - verify_plan over deliverables and criteria"]
    VERIFY --> VQ{"All criteria pass"}
    VQ -->|"failed steps, within MAX_ATTEMPTS and MAX_PLAN_REPAIRS"| PRUN
    VQ -->|"pass"| ASK["src/interface/approval.py - ApprovalGate.ask"]
    ASK --> DEC{"Decision"}
    DEC -->|"timeout, fail closed"| FIN
    DEC -->|"reject"| PLAN
    DEC -->|"approve"| LIVE["src/agentic/plan_execution.py - PlanExecutionMixin live run of approved actions only"]
    LIVE --> LQ{"Live verification passes"}
    LQ -->|"no, reversible per run_types.plan_is_reversible"| ROLL["Rollback of live changes"]
    ROLL --> FIN
    LQ -->|"yes"| FIN["src/agentic/run_finalization.py - RunFinalizationMixin producing RunReport"]

    FIN --> STORE["src/agentic/dag_store.py - DagStore.learn and save"]
    FIN --> EP["src/memory/memory.py - record_episodic and promote_to_ltm"]
    FIN --> LCYCLE["src/agentic/learn_cycle.py - run_learn_cycle"]
    LCYCLE --> GCHK["src/capabilities/skill_lifecycle.py - LifecycleStore.governor_check"]
    GCHK --> SBX

    STORE --> NEXT{"Next goal matches a stored DAG"}
    EP --> NEXT
    NEXT -->|"yes"| SIM["src/memory/memory.py - recall_both over episodes and knowledge"]
    SIM --> ADAPT["src/agentic/adapt.py - adapt_experience and src/agentic/dag.py - adapt_dag"]
    ADAPT --> PLAN
    NEXT -->|"no"| RES
```

## How it works

Entry is `main(argv)` in `src/system/main.py`, which parses arguments with `cli_parser.build_parser`, optionally hands off to `cli_webui.run_webui`, loads `Config.load`, and then constructs the run through `src/system/runtime.py`. Those helpers produce the model client (`MetaModelAPIClient.client_for_config`), the `Sandbox`, a lazily built `Memory`, a `Governor` for call/token caps, and an `ApprovalGate`, and they inject them into `GoalRunner` in `src/agentic/loop.py`. `GoalRunner` is the orchestrator: its constructor takes the client, sandbox, gate, memory, plugins, execution backend, budget, researcher, router, and mode, and its `run(goal, spec, research_report, live_actions)` drives the flow.

The mode decision selects between Plan (default), Ask (guided interview through `InterviewRunner`, closed by `Spec.verify`), and Execute (straight through). Research precedes planning via `Researcher.research`, and `PlanningMixin._plan` turns the goal, spec, research context, and recalled memory into a `DAG`. `PlanningMixin._research_and_replan` forms the replanning cycle bounded by `MAX_REPLANS`.

`PlanRunMixin._execute_plan` runs the DAG through `ToolRegistry.call` and `Sandbox.run`, then `verify_plan` checks deliverables and criteria by code. Failed steps only are repaired, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. New capabilities go through `preflight_plugin`/`scan_plugin` and human adoption approval before `commit_plugin` records lifecycle state. `ApprovalGate.ask` is the single human decision before any live action and fails closed on timeout; a rejection re-enters planning. Live execution runs only approved actions and rolls back on failure when the plan is reversible. `RunFinalizationMixin` produces the `RunReport` and persists the DAG via `DagStore.learn` plus episodic memory, so a later similar goal is recalled with `Memory.recall_both` and adapted by `adapt_experience` and `adapt_dag` before planning resumes.