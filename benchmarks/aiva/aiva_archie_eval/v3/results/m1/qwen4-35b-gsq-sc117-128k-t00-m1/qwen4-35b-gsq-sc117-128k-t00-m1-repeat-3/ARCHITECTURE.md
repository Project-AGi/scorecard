# Architecture

Aidon runs one goal at a time and drives it from a single entry point to a verified, human-approved result. `src/system/main.py` parses the request (`cli_parser.build_parser`, or `cli_webui.run_webui` for the browser surface), loads `Config`, and uses `src/system/runtime.py` to build every collaborator the run needs: the model client, the memory store (`_make_memory`), the governor (`_make_governor`), the sandbox (`_run_sandbox`), the web researcher (`_make_web_researcher`), and the approval gate (`_cli_gate` / `_scheduled_gate`). All of those are handed to `GoalRunner` in `src/agentic/loop.py`, whose `run(goal, spec, research_report, live_actions)` is the orchestrator.

# Diagram

```mermaid
flowchart TD
    U["User goal in plain language (chat, WhatsApp, Slack, or CLI)"]
    MAIN["src/system/main.py main(argv)"]
    PARSER["src/system/cli_parser.py build_parser and src/system/cli_webui.py run_webui"]
    CONF["src/system/config.py Config.load"]
    WIRE["src/system/runtime.py _make_memory, _make_governor, _run_sandbox, _make_web_researcher, _cli_gate"]
    MODEL["src/system/model_client.py ModelClient / HttpModelClient / MetaModelAPIClient"]
    RUNNER["src/agentic/loop.py GoalRunner.run(goal, spec, research_report, live_actions)"]
    MODE{"Mode selection: Plan, Ask, or Execute"}
    INT["src/agentic/interview.py InterviewRunner.start_from_message"]
    SPEC["src/agentic/spec.py Spec.verify and parse_spec_sheet"]
    ROUTE{"src/agentic/semantic_router.py and clef_router.py route the goal"}
    RECALL["src/memory/memory.py Memory.recall_both and conversation_context"]
    PLAN["src/agentic/planning.py PlanningMixin._plan"]
    DAGC["src/agentic/dag.py DAG.validate, topological_order, to_plan_steps"]
    NEEDRES{"Research needed before planning?"}
    RESEARCH["src/agentic/research.py Researcher.research returns ResearchReport"]
    REPLAN{"Replan? MAX_REPLANS"}
    CAPMISS{"Capability missing for a step?"}
    SCAN["src/capabilities/plugin_scan.py scan_plugin"]
    PLUGIN["src/capabilities/plugins.py PluginRegistry.adopt, preflight_plugin, ask_plugin_approval, commit_plugin"]
    EXEC["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    DAGEX["src/agentic/dag_executor.py DAGExecutor.execute and resume"]
    TOOLS["src/capabilities/tools.py ToolRegistry.call"]
    SB["src/capabilities/sandbox.py Sandbox.run returns SandboxResult"]
    VERIFY{"src/agentic/verify.py verify_plan passes?"}
    REPAIR{"Failed steps remain and attempts below MAX_ATTEMPTS?"}
    REACT["src/agentic/loop.py run_react fallback"]
    LIVE["src/agentic/plan_run.py live phase: approved steps only, verify, rollback on failure"]
    APPROVE["src/interface/approval.py ApprovalGate.ask returns Decision"]
    APPROVED{"Decision is approved?"}
    REPORT["src/agentic/run_types.py RunReport and format_run_stats"]
    LEARN["src/agentic/dag_store.py DagStore.learn, src/memory/memory.py record_episodic, src/capabilities/skill_lifecycle.py record_success"]
    GOV["src/agentic/governor.py Governor.check and record"]
    SIM{"A later goal matches a saved workflow?"}
    ADAPT["src/agentic/adapt.py adapt_experience and src/agentic/dag.py adapt_dag"]
    STOP["Run ends: no live action taken"]

    U --> MAIN
    MAIN --> PARSER
    MAIN --> CONF
    MAIN --> WIRE
    MAIN --> RUNNER
    WIRE --> MODEL
    RUNNER --> MODE
    MODE --> INT
    INT --> SPEC
    SPEC --> RUNNER
    MODE --> ROUTE
    ROUTE --> RECALL
    ROUTE --> REACT
    REACT --> RUNNER
    RUNNER --> PLAN
    PLAN --> RECALL
    PLAN --> DAGC
    DAGC --> NEEDRES
    NEEDRES --> RESEARCH
    RESEARCH --> REPLAN
    REPLAN --> PLAN
    NEEDRES --> EXEC
    REPLAN --> EXEC
    EXEC --> CAPMISS
    CAPMISS --> SCAN
    SCAN --> PLUGIN
    PLUGIN --> TOOLS
    CAPMISS --> TOOLS
    TOOLS --> SB
    SB --> EXEC
    EXEC --> VERIFY
    VERIFY --> REPAIR
    REPAIR --> EXEC
    REPAIR --> LIVE
    VERIFY --> LIVE
    LIVE --> APPROVE
    APPROVE --> APPROVED
    APPROVED --> REPORT
    APPROVED --> STOP
    REPORT --> LEARN
    LEARN --> GOV
    LEARN --> SIM
    SIM --> ADAPT
    ADAPT --> PLAN
```

# How it works

The whole run is funnelled through one object. `GoalRunner.run(goal, spec, research_report, live_actions)` in `src/agentic/loop.py` owns the order of work, and the mixins it inherits supply the phases: `PlanningMixin` builds the plan, `PlanRunMixin` validates, repairs and executes it, `ToolDispatchMixin` dispatches tool calls, and `RunSupportMixin` / `RunFinalizationMixin` close the run out. Nothing is executed by the model directly — `src/capabilities/tools.py` `ToolRegistry.call` is the only tool surface the loop invokes, and it runs commands through `Sandbox.run`, which reports a `SandboxResult` whose `ok()` decides success.

Mode selection happens before planning. Ask mode routes to `InterviewRunner.start_from_message`, which converses until a `Spec` exists, then `Spec.verify` (or `parse_spec_sheet` for an attached spec sheet) turns chat answers into a verified specification before it is handed to the runner. Routing decisions (`semantic_router.py`, `clef_router.py`) can also short-circuit into the `run_react` fallback path instead of a full plan.

Planning recalls before it writes: `PlanningMixin._plan` pulls memory context and failure lessons, then produces steps that `dag.py` validates, topologically orders and converts to plan steps. If research is required, `Researcher.research` returns a `ResearchReport`, and `_research_and_replan` loops back into planning up to `MAX_REPLANS`. Missing capabilities are handled out of band: `scan_plugin` screens a candidate, `PluginRegistry.adopt` preflights it and asks the approval gate, and `commit_plugin` makes its tools callable in the current run and every later one.

Verification is evidence-based. `verify_plan` checks deliverables against criteria in the workdir, and only failed steps are retried, bounded by `MAX_ATTEMPTS`. Live execution then runs only what `ApprovalGate.ask` approved — the gate fails closed on timeout — and rolls back on failure when the plan is reversible. Finally the run learns: `DagStore.learn` persists the DAG, `Memory.record_episodic` stores the episode, and `LifecycleStore.record_success` advances the skill, all capped by `Governor.check` / `record`. A later similar goal is matched by similarity and adapted via `adapt_experience` / `adapt_dag` rather than planned from scratch, feeding the same planning phase again.