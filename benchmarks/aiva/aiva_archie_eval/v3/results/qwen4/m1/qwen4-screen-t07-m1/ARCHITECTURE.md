# Architecture

Aidon turns one plain-language goal into a verified result. Everything starts in `src/system/main.py`: `main(argv)` loads `Config` from the Aidon home and `.env`, then uses the shared constructors in `src/system/runtime.py` to build the run — `model_client.client_for_config` for the reasoning client, `_make_memory` (behind `_LazyMemory`) for recall, `_make_governor` for fail-closed caps, `_cli_gate` for the human approval gate, and `_run_sandbox` / `_run_workspace` for execution. It then hands the goal to `GoalRunner.run` in `src/agentic/loop.py`.

The mode decision comes first. Plan mode is the default; Ask mode runs `InterviewRunner.start_from_message` until `Spec.verify` reports a verified specification, and an attached spec sheet enters through `load_attached_spec` and `parse_spec_sheet`. Before planning, `PlanningMixin._memory_context` recalls episodes and knowledge from `Memory`, which is backed by `make_store` (SQLite+FAISS preferred, Qdrant fallback). If a similar saved workflow is recalled, `DAG.adapt_dag` and `adapt.adapt_experience` instantiate it; otherwise `_plan` builds a fresh plan, using trusted skill text from `PluginRegistry.skill_texts`. `DAG.validate_strict` and `topological_order` must pass, and `_research_and_replan` may loop back to `_plan` within `MAX_REPLANS`.

Execution is deliberate: `PlanRunMixin._execute_plan` (or `DAGExecutor.execute`, `execute_parallel`, `resume` for a checkpointed DAG) dispatches through `ToolRegistry.call` or `PluginRegistry.call` into `Sandbox.run`, so nothing runs unisolated. `verify.verify_plan` checks deliverables against acceptance criteria by code, and only failed steps are repaired, bounded by `MAX_ATTEMPTS`. One `ApprovalGate.ask` decision card precedes any live action and fails closed on timeout; approved work is executed, re-verified, and rolled back on failure. Finally the run learns: `DagStore.learn` persists the DAG for later recall, `Memory` records the episode, and `LifecycleStore` plus `Governor.record` account for skill and budget state.

## Diagram

```mermaid
flowchart TD
    USER["User goal in plain language<br/>chat, WhatsApp, Slack, or CLI"]
    MAIN["src/system/main.py<br/>main(argv) parses args and starts the run"]
    CFG["src/system/config.py<br/>Config.load reads home and dotenv"]
    RT["src/system/runtime.py<br/>_run_sandbox, _run_workspace, _make_memory,<br/>_make_governor, _cli_gate, _make_web_researcher"]
    MC["src/system/model_client.py<br/>client_for_config, chat, chat_response"]
    GATE["src/interface/approval.py<br/>ApprovalGate.ask returns a Decision"]
    GOV["src/agentic/governor.py<br/>Governor.check and Governor.record"]
    MEM["src/memory/memory.py<br/>Memory recall_both, record_episodic, promote_to_ltm"]
    STORE["src/memory/stores.py<br/>make_store, SQLite+FAISS, Qdrant, SQLite, in-memory"]
    SANDBOX["src/capabilities/sandbox.py<br/>Sandbox.run in an isolated workdir"]
    TOOLS["src/capabilities/tools.py<br/>ToolRegistry.call dispatches sandbox tools"]
    PLUGINS["src/capabilities/plugins.py<br/>PluginRegistry.load_all, skill_texts, call"]
    SKILL["src/capabilities/skill_lifecycle.py<br/>LifecycleStore, state, record_success, record_failure"]
    RUNNER["src/agentic/loop.py<br/>GoalRunner.run with goal, spec, research_report"]
    MODE{"Which mode?"}
    IV["src/agentic/interview.py<br/>InterviewRunner.start_from_message"]
    SHEET["src/agentic/interview.py<br/>load_attached_spec with parse_spec_sheet"]
    SPEC["src/agentic/spec.py<br/>Spec.verify and spec_sheet"]
    SPECOK{"Spec verified?"}
    RECALL["src/agentic/planning.py<br/>PlanningMixin._memory_context"]
    SIM{"Similar saved workflow recalled?"}
    ADAPT["src/agentic/adapt.py<br/>adapt_experience, generalize_nodes,<br/>instantiate_template"]
    DAGADAPT["src/agentic/dag.py<br/>DAG.adapt_dag, compose_dags, combine_dags"]
    PLAN["src/agentic/planning.py<br/>PlanningMixin._plan with trusted skill text"]
    DAGBUILD["src/agentic/dag.py<br/>DAG validate_strict, topological_order, to_plan_steps"]
    DAGOK{"DAG valid?"}
    RESEARCH["src/agentic/research.py<br/>Researcher.research returns ResearchReport"]
    REPLAN{"Findings force a replan?"}
    EXEC["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan"]
    DAGEXEC["src/agentic/dag_executor.py<br/>DAGExecutor.execute, execute_parallel, resume"]
    STEP{"Step ran and criteria verified?"}
    VERIFY["src/agentic/verify.py<br/>verify_plan, check_criterion, read_deliverable"]
    ATTEMPT{"Attempts left, MAX_ATTEMPTS?"}
    REPAIR["src/agentic/planning.py<br/>PlanningMixin._plan with failure_context"]
    REVERSIBLE{"Plan reversible?"}
    LIVE["Live execution of approved actions only<br/>via ToolRegistry.call or PluginRegistry.call into Sandbox.run"]
    REVERIFY{"Live verification passed?"}
    ROLLBACK["Rollback on failure<br/>run_types.plan_is_reversible"]
    APPROVED{"ApprovalGate.ask Decision"}
    DECIDE["src/interface/approval.py<br/>human decision card, fail closed on timeout"]
    LEARN["src/agentic/dag_store.py<br/>DagStore.learn and save"]
    EPISODE["src/memory/memory.py<br/>record_episodic and record"]
    LIFE["src/capabilities/skill_lifecycle.py<br/>record_success or record_failure"]
    IDLE["src/agentic/learn_cycle.py<br/>run_learn_cycle consolidates the library"]
    REPORT["src/system/main.py<br/>format_run_stats and RunReport delivery"]
    PREFLIGHT["src/capabilities/plugins.py<br/>preflight_plugin and scan_plugin"]
    ADOPTGATE["src/capabilities/plugins.py<br/>ask_plugin