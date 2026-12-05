# Architecture

Aidon is a single-process goal executor. A goal arrives from any surface — the WebUI, WhatsApp, Slack, or the command line — and `src/system/main.py` turns it into a running `GoalRunner`. Before the loop starts, `src/system/config.py` supplies the `Config`, `model_client.MetaModelAPIClient.client_for_config` builds the one `ModelClient` interface every agentic phase speaks through, and `src/system/runtime.py` assembles the rest: `Governor`, memory (via `_LazyMemory`), the web researcher, the sandbox, the workspace, and the approval gate.

Inside `GoalRunner.run(goal, spec, research_report, live_actions)` the flow is mode-driven. Plan mode goes straight to planning; Ask mode hands the message to `InterviewRunner`, which fills the `Spec` sheet and re-asks while `Spec.verify()` still finds placeholders; an attached spec sheet is parsed instead of interviewed. Recall comes first — `Memory.recall_both` over episodic and knowledge collections, backed by `stores.make_store` hybrid dense+sparse ranking — and failures can inject lessons into the next plan.

`PlanningMixin._plan` produces steps, deliverables, and acceptance criteria; a similar saved workflow is generalized by `adapt_experience` and re-instantiated through `DAG.adapt_dag`, `compose_dags`, or `combine_dags`, then `DAG.validate`, `topological_order`, and `to_plan_steps`. `_research_and_replan` can loop back into `Researcher`.

`PlanRunMixin._execute_plan` drives `DAGExecutor`, which runs nodes serially or in parallel through `ToolRegistry.call` and `Sandbox.run`, checkpointing so `resume()` can pick up after a crash. `verify_plan` checks deliverables by code; failed steps are repaired only, at most three attempts, with a bounded number of plan repairs.

Consequential work pauses at `ApprovalGate.ask`, which fails closed on timeout. Approved actions run live, verified, with rollback. Finally `DagStore.learn`, `Memory.record_episodic`/`promote_to_ltm`, and `LifecycleStore` persist the workflow and skill state under the `Governor` caps, and the idle `learn_cycle` consolidates the library.

## Diagram

```mermaid
flowchart TD
  %% ---- entry ----
  GOAL(["User goal in plain language — WebUI, WhatsApp, Slack, or CLI"])
  MAIN["src/system/main.py — main(argv)"]
  PARSER["src/system/cli_parser.py — build_parser()"]
  CFG["src/system/config.py — Config.load(home)"]
  CLIENT["src/system/model_client.py — MetaModelAPIClient.client_for_config(config)"]
  MC["ModelClient — chat, chat_stream, chat_response"]
  RT["src/system/runtime.py — _make_governor, _make_memory, _make_web_researcher, _run_sandbox, _run_workspace, _cli_gate"]
  GOV["src/agentic/governor.py — Governor"]
  MEM["src/memory/memory.py — Memory"]
  SANDBOX["src/capabilities/sandbox.py — Sandbox"]
  GATE["src/interface/approval.py — ApprovalGate"]
  EXTRA["src/system/goal_tools.py — _goal_extra_tools"]

  %% ---- modes ----
  MODE{"Mode — plan, ask, execute, or attached spec sheet"}
  IV["src/agentic/interview.py — InterviewRunner.start_from_message"]
  SHEET["src/agentic/interview.py — load_attached_spec"]
  PARSE["src/agentic/spec.py — parse_spec_sheet"]
  VERIFY_SPEC{"src/agentic/spec.py — Spec.verify — placeholders remain"}

  %% ---- runner ----
  RUNNER["src/agentic/loop.py — GoalRunner.run(goal, spec, research_report, live_actions)"]
  RECALL["src/memory/memory.py — Memory.recall_both(query, episode_limit, knowledge_limit)"]
  STORE["src/memory/stores.py — make_store — SQLite+FAISS, Qdrant, or SQLite"]
  RESEARCH["src/agentic/research.py — Researcher.research(question, urls, claims)"]
  REPORT["src/agentic/research.py — ResearchReport with Source evidence"]

  %% ---- planning ----
  PLAN["src/agentic/planning.py — PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)"]
  LESSONS["src/agentic/planning.py — _failure_lessons_note(goal)"]
  RECALLED{"Saved workflow recalled and similar enough"}
  ADAPT["src/agentic/adapt.py — adapt_experience(experience, new_goal, client)"]
  DAG["src/agentic/dag.py — DAG.adapt_dag, compose_dags, combine_dags"]
  VALID{"src/agentic/dag.py — DAG.validate and topological_order"}
  STEPS["src/agentic/dag.py — DAG.to_plan_steps"]
  REPLAN["src/agentic/planning.py — _research_and_replan(plan, goal, spec)"]

  %% ---- execution ----
  EXECPLAN["src/agentic/plan_run.py — PlanRunMixin._execute_plan(goal, plan)"]
  DAGEXEC["src/agentic/dag_executor.py — DAGExecutor.execute or execute_parallel"]
  RESUME{"src/agentic/dag_executor.py — DAGExecutor.resume after crash checkpoints"}
  TOOLS["src/capabilities/tools.py — ToolRegistry.call(name, args)"]
  RUN["Sandbox.run(command, env, input_text) — Modal, Docker, subprocess, or SSH"]
  STEPRESULT{"SandboxResult.ok()"}
  REPAIR["Plan repair — failed steps only, MAX_ATTEMPTS = 3, MAX_PLAN_REPAIRS"]

  %% ---- verification ----
  VERIFY["src/agentic/verify.py — verify_plan(workdir, deliverables, criteria)"]
  VOK{"All acceptance criteria met by code evidence"}

  %% ---- approval and live ----
  LIVE{"Live actions required and plan_is_reversible"}
  ASK["src/interface/approval.py — ApprovalGate.ask(kind, title, body)"]
  DEC["Decision — approved, rejected, or fail-closed timeout"]
  LIVEEXEC["Live execution of approved actions, verified, rollback on failure"]

  %% ---- learn ----
  LEARN["src/agentic/dag_store.py — DagStore.learn(goal, nodes)"]
  EPISODE["src/memory/memory.py — record_episodic, promote_to_ltm, record_summary"]
  SKILL["src