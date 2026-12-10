# Architecture

Aidon's goal execution is a single loop, entered from `src/system/main.py` and owned by `GoalRunner` in `src/agentic/loop.py`. Configuration (`src/system/config.py`) and the runtime helpers in `src/system/runtime.py` build the pieces the loop needs — memory, governor, web researcher, sandbox or workspace — and a model client (`src/system/model_client.py`) supplies the reasoning calls. The user's goal is then routed (`src/agentic/router.py`) and handed to `GoalRunner.run(goal, spec, research_report, live_actions)`.

From there the flow branches on mode. Ask mode runs `InterviewRunner` (`src/agentic/interview.py`) to turn chat answers into a `Spec` (`src/agentic/spec.py`), or loads an attached spec sheet; an attached spec is verified and passed straight through. Plan mode and Execute mode skip the interview. Either way the runner recalls past episodes and knowledge through `Memory.recall_both`; if a similar experience exists it is adapted (`src/agentic/adapt.py`, `DAG.adapt_dag`, `compose_dags`) instead of re-planned from scratch.

Planning (`PlanningMixin._plan`) produces a DAG of steps with deliverables and acceptance criteria, which `PlanRunMixin._execute_plan` validates and runs through `DAGExecutor` and `ToolRegistry.call` into `Sandbox.run`. Research (`Researcher.research`) can trigger `_research_and_replan`, looping back to planning. Results are checked by code in `verify.py`; failed steps are repaired within `MAX_ATTEMPTS` / `MAX_PLAN_REPAIRS`, looping back to `_plan` with failure context. Live actions pass `ApprovalGate.ask`, which fails closed on timeout. On completion `RunFinalizationMixin` persists the DAG (`DagStore.learn`) and the episode (`Memory.record_episodic`), and `Governor.check` bounds calls, tokens, and learns per conversation.

## Diagram

```mermaid
flowchart TD
    U["User goal - chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main(argv)"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    MAIN --> RT["src/system/runtime.py - _make_memory, _make_governor, _make_web_researcher, _run_sandbox"]
    CFG --> MC["src/system/model_client.py - ModelClient"]
    RT --> MEM["src/memory/memory.py - Memory"]
    RT --> GOV["src/agentic/governor.py - Governor"]
    MEM --> ROUTE["src/agentic/router.py - intent routing and workflow selection"]
    MC --> ROUTE
    ROUTE --> RUN["src/agentic/loop.py - GoalRunner.run(goal, spec, research_report, live_actions)"]
    RUN --> MODE{"mode?"}
    MODE -- "Ask" --> IV["src/agentic/interview.py - InterviewRunner.start_from_message"]
    IV --> SPECD{"spec sheet attached?"}
    SPECD -- "yes" --> PARSE["src/agentic/spec.py - parse_spec_sheet"]
    PARSE --> SPVERIFY["src/agentic/spec.py - Spec.verify"]
    SPECD -- "no" --> IVQ["interview questions in chat"]
    IVQ --> SPVERIFY
    SPVERIFY --> RECALL
    MODE -- "Plan or Execute" --> RECALL["src/memory/memory.py - Memory.recall_both"]
    RECALL --> HASAD{"similar past experience?"}
    HASAD -- "yes" --> ADAPT["src/agentic/adapt.py - adapt_experience"]
    ADAPT --> DAGAD["src/agentic/dag.py - DAG.adapt_dag and compose_dags"]
    DAGAD --> COMPOSE["src/agentic/loop.py - GoalRunner._composed_plan"]
    HASAD -- "no" --> PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    COMPOSE --> EXECP
    PLAN --> RESEARCH["src/agentic/research.py - Researcher.research"]
    RESEARCH --> REPLAN{"replan after research?"}
    REPLAN -- "yes, within MAX_REPLANS" --> PLAN
    REPLAN -- "no" --> EXECP["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    EXECP --> DAGVAL["src/agentic/dag.py - DAG.validate and to_plan_steps"]
    DAGVAL --> DEX["src/agentic/dag_executor.py - DAGExecutor.execute"]
    DEX --> STEPRES{"step attempt ok?"}
    STEPRES -- "no, within MAX_ATTEMPTS" --> DEX
    STEPRES -- "yes" --> TOOLS["src/capabilities/tools.py - ToolRegistry.call"]
    TOOLS --> SANDBOX["src/capabilities/sandbox.py - Sandbox.run"]
    SANDBOX --> VERIFY["src/agentic/verify.py - verify_plan and check_criterion"]
    VERIFY --> PASS{"all criteria pass?"}
    PASS -- "no" --> REPAIR{"repair budget left?"}
    REPAIR -- "yes" --> PLAN
    REPAIR -- "no" --> STOP["run stopped - fail closed"]
    PASS -- "yes" --> NEEDSLIVE{"live action required?"}
    NEEDSLIVE -- "no" --> FINAL
    NEEDSLIVE -- "yes" --> GATE["src/interface/approval.py - ApprovalGate.ask"]
    GATE --> DEC{"Decision"}
    DEC -- "approve" --> LIVE["live execution of approved actions only"]
    DEC -- "reject or timeout" --> STOP
    LIVE --> FINAL["src/agentic/run_finalization.py - RunFinalizationMixin"]
    FINAL --> LEARN["src/agentic/dag_store.py - DagStore.learn"]
    FINAL --> EPL["src/memory/memory.py - Memory.record_episodic"]
    FINAL --> SKILL["src/capabilities/skill_lifecycle.py - LifecycleStore.record_success"]
    LEARN --> GOVCHK{"Governor.check within caps?"}
    GOVCHK -- "yes" --> DONE["goal complete"]
    GOVCHK -- "no" --> STOP
    PLAN -. "capability gap" .-> TRIAGE["src/agentic/capability_triage.py - capability triage"]
    TRIAGE --> ADOPT["src/capabilities/plugins.py - PluginRegistry.adopt"]
    ADOPT --> PREFLIGHT["src/capabilities/plugins.py - preflight_plugin and scan_plugin"]
    PREFLIGHT --> SANDBOX
    PREFLIGHT --> PGATE{"human approval?"}
    PGATE -- "yes" --> COMMIT["src/capabilities/plugins.py - PluginRegistry.commit_plugin"]
    COMMIT --> PLAN
    PGATE -- "no" --> PLAN

## How it works

The architecture is deliberately narrow: one entry point, one runner, and every consequential step gated by code or by a human. `main(argv)` parses the command line, loads `Config`, and uses `runtime.py` factories to assemble memory, the governor, the researcher, and the sandbox or workspace before constructing `GoalRunner`. All model traffic goes through `ModelClient`, so the reasoning backend can be swapped without touching the loop.

`GoalRunner.run` is the only path from a goal to completion. It branches on `mode`: Ask mode drives `InterviewRunner`, which asks questions in chat or parses an attached spec sheet, and the resulting `Spec` is verified before it is used. Recall happens for every mode, and when a similar past episode is found the DAG is adapted rather than rebuilt, which is the token-saving path described in the README.

Execution is a DAG, not a list. `PlanRunMixin._execute_plan` validates the DAG, and `DAGExecutor` runs it with checkpoints so a crashed run can resume. Steps execute inside `Sandbox` via `ToolRegistry.call`, and success is decided by `verify_plan` reading actual deliverables rather than by model assertion. Failures loop back into planning within bounded attempt and repair counts; approval loops fail closed. Completed runs are written back to `DagStore` and episodic memory, and the governor caps calls, tokens, and learns per conversation.