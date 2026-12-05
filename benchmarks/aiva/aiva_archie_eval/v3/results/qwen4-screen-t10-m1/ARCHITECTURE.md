# Architecture

Aidon executes a goal through a single orchestration chain that starts at the command line and ends in a run report, with the goal loop as the spine of that chain.

## Diagram

```mermaid
flowchart TD
  U["User goal: WebUI, WhatsApp, Slack, or CLI"]
  MAIN["src/system/main.py :: main(argv)"]
  CLI["src/interface/cli_webui.py :: run_webui"]
  PARSER["src/system/cli_parser.py :: build_parser"]
  CFG["src/system/config.py :: Config.load and Config.ensure_home"]
  RT["src/system/runtime.py :: _run_sandbox, _run_workspace, _cli_gate, _make_governor, _make_web_researcher, make_deep_researcher"]
  MODEL["src/system/model_client.py :: client_for_config: HttpModelClient, NativeModelClient, MetaModelAPIClient, FakeClient"]
  GOV["src/agentic/governor.py :: Governor.check and record"]
  RUNNER["src/agentic/loop.py :: GoalRunner.run(goal, spec, research_report, live_actions)"]
  MODE{"Mode: Plan, Ask, Execute, or attached spec sheet"}
  INTERVIEW["src/agentic/interview.py :: InterviewRunner.start_from_message"]
  SHEET["src/agentic/spec.py :: Spec.parse_spec_sheet"]
  SPECREADY{"Spec verified"}
  SPEC["src/agentic/spec.py :: Spec.verify"]
  RECALL["src/agentic/planning.py :: PlanningMixin._memory_context"]
  MEMORY["src/memory/memory.py :: Memory.recall, recall_both, conversation_history"]
  STORES["src/memory/stores.py :: make_store, hybrid search, retention_rank"]
  RESEARCH["src/agentic/research.py :: Researcher.research"]
  REPORT["src/agentic/research.py :: ResearchReport"]
  REPLAN{"Replan needed"}
  EXP["src/agentic/adapt.py :: adapt_experience, adapt_tools_skills"]
  COMPOSE["src/agentic/loop.py :: _composed_plan, _propose_join_step"]
  DAGS["src/agentic/dag.py :: adapt_dag, compose_dags, combine_dags"]
  PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
  DAGOK{"DAG valid"}
  DAG["src/agentic/dag.py :: DAG.validate, topological_order, to_plan_steps"]
  BACKEND{"Execution backend"}
  SANDBOX["src/capabilities/sandbox.py :: Sandbox.run"]
  TOOLS["src/capabilities/tools.py :: ToolRegistry.call"]
  TOOLSCELL{"Sandbox OK"}
  MIXIN["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]
  STEPS["src/agentic/dag_executor.py :: DAGExecutor.execute, execute_parallel, resume with checkpoints"]
  VERIFY["src/agentic/verify.py :: verify_plan, check_criterion, read_deliverable, budget_currency_criteria"]
  VSTATUS{"Plan verified"}
  REPAIR["src/agentic/plan_run.py :: repair failed steps, MAX_ATTEMPTS"]
  LIVEGATE{"Live action required"}
  APPROVAL["src/interface/approval.py :: ApprovalGate.ask"]
  DECISION{"ApprovalGate Decision"}
  LIVE["src/capabilities/plugins.py :: PluginRegistry.call with src/capabilities/sandbox.py :: Sandbox"]
  TOOL "LIVEBACK"
```

(Re-issued cleanly:)

```mermaid
flowchart TD
  U["User goal in WebUI, WhatsApp, Slack, or CLI"]
  MAIN["src/system/main.py :: main(argv)"]
  CLI["src/interface/cli_webui.py :: run_webui"]
  PARSER["src/system/cli_parser.py :: build_parser"]
  CFG["src/system/config.py :: Config.load and Config.ensure_home"]
  RT["src/system/runtime.py :: _run_sandbox, _run_workspace, _cli_gate, _make_governor, _make_web_researcher, make_deep_researcher"]
  MODEL["src/system/model_client.py :: client_for_config: HttpModelClient, NativeModelClient, MetaModelAPIClient, FakeClient"]
  GOV["src/agentic/governor.py :: Governor.check and Governor.record"]
  RUNNER["src/agentic/loop.py :: GoalRunner.run(goal, spec, research_report, live_actions)"]
  MODE{"Goal mode: Plan, Ask, Execute, or attached spec sheet"}
  INTERVIEW["src/agentic/interview.py :: InterviewRunner.start_from_message"]
  SHEET["src/agentic/spec.py :: Spec.parse_spec_sheet"]
  SPECREADY{"Spec ready and verified"}
  SPEC["src/agentic/spec.py :: Spec.verify"]
  RECALL["src/agentic/planning.py :: PlanningMixin._memory_context"]
  MEMORY["src/memory/memory.py :: Memory.recall, recall_both, conversation_history"]
  STORES["src/memory/stores.py :: make_store, hybrid search, retention_rank"]
  RESEARCH["src/agentic/research.py :: Researcher.research"]
  REPORT["src/agentic/research.py :: ResearchReport"]
  REPLAN{"Research gaps found, replan"}
  EXP["src/agentic/adapt.py :: adapt_experience, adapt_tools_skills"]
  COMPOSE["src/agentic/loop.py :: _composed_plan, _propose_join_step"]
  DAGS["src/agentic/dag.py :: adapt_dag, compose_dags, combine_dags"]
  PLAN["src/agentic/planning.py :: PlanningMixin._plan"]
  DAGOK{"DAG valid"}
  DAG["src/agentic/dag.py :: DAG.validate, topological_order, to_plan_steps"]
  BACKEND{"Execution backend"}
  SANDBOX["src/capabilities/sandbox.py :: Sandbox.run"]
  TOOLS["src/capabilities/tools.py :: ToolRegistry.call"]
  TOOLSOK{"Tool call succeeded"}
  MIXIN["src/agentic/plan_run.py :: PlanRunMixin._execute_plan"]
  STEPSRC["src/agentic/dag_executor.py :: DAGExecutor.execute, execute_parallel, resume with checkpoints"]
  VERIFY["src/agentic/verify.py :: verify_plan, check_criterion, read_deliverable, budget_currency_criteria"]
  VSTATUS{"Plan verified"}
  REPAIR["src/agentic/plan_run.py :: repair failed steps, MAX_ATTEMPTS"]
  LIVEGATE{"Live action required"}
  APPROVAL["src/interface/approval.py :: ApprovalGate.ask"]