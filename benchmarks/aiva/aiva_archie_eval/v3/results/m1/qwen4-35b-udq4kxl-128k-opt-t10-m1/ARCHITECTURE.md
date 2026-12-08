# Architecture

Aidon's goal execution starts in the command line. `src/system/main.py:main(argv)` loads `src/system/config.py:Config`, and builds the rest of the run from the helpers in `src/system/runtime.py` (`_run_sandbox`, `_run_workspace`, `_make_governor`, `_make_memory`, `_cli_gate`, `_make_web_researcher`, `make_deep_researcher`). Models come from `src/system/model_client.py`, where `ModelClient` defines one interface and `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient` implement it.

The goal is then handed to `src/agentic/loop.py:GoalRunner.run`. `src/system/config.py`, `src/system/runtime.py`, `src/system/model_client.py`, and `src/system/main.py` are shell scripts; every other Aidon module is a Python module.

Before any expensive inference the run checks `src/agentic/governor.py:Governor.check` (fail-closed caps on calls, tokens, learns), then chooses a mode. Ask mode runs `src/agentic/interview.py:InterviewRunner`, whose answers are checked by `src/agentic/spec.py:Spec.verify`; an attached spec sheet enters through `parse_spec_sheet` / `load_attached_spec`. Facts come from `src/agentic/research.py:Researcher` as a `ResearchReport`, and recall comes from `src/memory/memory.py:Memory` over the stores in `src/memory/stores.py`; `_memory_context` and `trusted` skill texts from `src/capabilities/plugins.py:PluginRegistry.skill_texts` feed the plan.

`src/agentic/planning.py:PlanningMixin._plan` produces `src/agentic/run_types.py:Plan` and `Step`s, shaped as a `src/agentic/dag.py:DAG` (validated, topologically ordered, converted by `to_plan_steps`), and `_research_and_replan` may loop back while replans remain under `MAX_REPLANS`.

`src/agentic/plan_run.py:PlanRunMixin._execute_plan` runs the work through `src/capabilities/tools.py:ToolRegistry` and `src/capabilities/sandbox.py:Sandbox.run`, or top-down with `src/agentic/dag_executor.py:DAGExecutor` (checkpoints, parallel workers). `src/capabilities/plugin_generation.py`, `plugin_scan.py`, `plugin_acceptance.py`, and `plugins.py` cover tool acquisition: generate, `scan_plugin`/`preflight_plugin` in the sandbox, `ask_plugin_approval`, then `adopt`/`commit_plugin`.

`src/agentic/verify.py:verify_plan` decides by code alone, with an optional model second opinion selected by `_model_verifier_wanted`. Failures repair through `src/agentic/verify.py` criteria and `_execute_plan`, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. `src/interface/approval.py:ApprovalGate.ask` returns a `Decision`; anything other than approve stops the run, and approve executes only the approved actions. Finalization in `src/agentic/run_finalization.py` yields `src/agentic/run_types.py:RunReport` and learns: `src/agentic/dag_store.py:DagStore.learn`, `src/capabilities/skill_lifecycle.py:LifecycleStore.record_success` / `record_failure`, and `src/agentic/learn_cycle.py:run_learn_cycle` during idle time.

## Diagram

```mermaid
flowchart TD
    GOAL["user goal: chat / WhatsApp / Slack / CLI"] --> MAIN["src/system/main.py :: main argv"]
    MAIN --> CFG["src/system/config.py :: Config.load"]
    CFG --> RT["src/system/runtime.py :: _run_sandbox _run_workspace _make_governor _make_memory _cli_gate _make_web_researcher"]
    RT --> MODEL["src/system/model_client.py :: MetaModelAPIClient.client_for_config HttpModelClient NativeModelClient"]
    RT --> GATEBUILD["src/interface/approval.py :: ApprovalGate"]
    MAIN --> LOOP["src/agentic/loop.py :: GoalRunner.run"]
    MODEL --> LOOP
    LOOP --> GOV{"src/agentic/governor.py :: Governor.check within caps"}
    GOV -->|"over caps"| STOPG["halt run: governor fails closed"]
    GOV -->|"within caps"| MODE{"mode: plan, ask, or execute"}
    MODE -->|"ask"| INT["src/agentic/interview.py :: InterviewRunner.start_from_message"]
    ATT["attached spec sheet"] --> SPECP["src/agentic/spec.py :: parse_spec_sheet"]
    SPECP --> INT
    INT --> SPECV["src/agentic/spec.py :: Spec.verify"]
    SPECV --> MEM
    MODE -->|"plan"| MEM["src/memory/memory.py :: Memory.recall_both"]
    MODE -->|"execute"| EXEC
    MEM --> PLANSRC["src/agentic/planning.py :: PlanningMixin._memory_context"]
    SKILLS["src/capabilities/sandbox.py workdir"] --> TOOLS
    PLUGINS -->|"trusted skill texts"| PLANSRC
    PLANSRC --> PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
    RT --> RESEARCH["src/agentic/research.py :: Researcher.research"]
    RESEARCH --> REPORT["src/agentic/loop.py :: ResearchReport"]
    REPORT --> REPLAN["src/agentic/planning.py :: PlanningMixin._research_and_replan"]
    PLAN --> DAG["src/agentic/dag.py :: DAG validate and topological_order"]
    DAG --> DAGEXEC{"src/agentic/dag_executor.py :: DAGExecutor.execute or execute_parallel"}
    DAGEXEC --> EXEC["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]
    EXEC --> TOOLS["src/capabilities/tools.py :: ToolRegistry.call"]
    EXEC -->_SANDBOX["src/capabilities/sandbox.py :: Sandbox.run"]
    TOOLS --> RESULT["src/capabilities/sandbox.py :: SandboxResult"]
    _SANDBOX --> RESULT
    NEWTOOL{"new tool or skill needed"} -->|yes| GEN["src/capabilities/plugin_generation.py :: generate plugin"]
    TOOLS --> NEWTOOL
    GEN --> SCAN["src/capabilities/plugin_scan.py :: scan_plugin and preflight_plugin"]
    SCAN --> TOOLAPPROVE{"src/capabilities/plugins.py :: ask_plugin_approval"}
    TOOLAPPROVE -->|"rejected"| DISCARD["plugin discarded"]
    TOOLAPPROVE -->|"approved"| ADOPT["src/capabilities/plugins.py :: PluginRegistry.adopt and commit_plugin"]
    ADOPT --> LIFECYCLE["src/capabilities/skill_lifecycle.py :: LifecycleStore.record_learn"]
    LIFECYCLE --> PLUGINS["src/capabilities/plugins.py :: PluginRegistry.tool_names and skill_texts"]
    PLUGINS --> TOOLS
    RESULT --> VERIFY{"src/agentic/verify.py :: verify_plan criteria pass"}
    REPLAN -->|"replans left under MAX_REPLANS"| PLAN
    REPLAN -->|"no replans left"| DAG
    VERIFY -->|"failed, attempts left"| REPAIR["src/agentic/plan_run.py :: repair failed step"]
    REPAIR --> EXEC
    VERIFY -->|"passed"| APPROVAL{"src/interface/approval.py :: ApprovalGate.ask decision"}
    GATEBUILD -.-> APPROVAL
    APPROVAL -->|"approve"| LIVE["src/agentic/loop.py :: live text approved actions only"]
    APPROVAL -->|"reject / timeout"| STOPR["stop run: fail closed"]
    LIVE --> FINAL["src/agentic/run_finalization.py :: finalize run"]
    VERIFY -->|"passed"| FINAL
    FINAL --> REPORTOUT["src/agentic/run_types.py :: RunReport"]
    FINAL --> LEARNDAG["src/agentic/dag_store.py :: DagStore.learn"]
    FINAL --> LEARNMEM["src/memory/memory.py :: Memory.record_episodic"]
    LEARNDAG --> LIB["src/capabilities/skill_library.py : skill library"]
    LIB --> SKILLS
    LEARNCYCLE["src/agentic/learn_cycle.py :: run_learn_cycle idle pass"] --> GOVCHK["src/capabilities/skill_lifecycle.py :: LifecycleStore.governor_check"]
    GOVCHK --> LIB
```

## How it works

Aidon keeps a strict separation between *doing work* and *claiming it worked*. The shell scripts `main.py`, `config.py`, `runtime.py`, and `model_client.py` only assemble a run; every other module is Python. `GoalRunner` is the spine: it pulls in `PlanningMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, and `RunSupportMixin`, and it never lets a model's assertion substitute for evidence — `src/agentic/verify.py:verify_plan` is the only thing allowed to call a step done, and it may take a `_model_verifier_wanted` second opinion.