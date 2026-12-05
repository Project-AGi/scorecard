# Architecture

Aidon turns one plain-language goal into a verified run. This document describes the goal-execution path only, using the components that exist in the pinned snapshot (`src/`, commit 5ecbbdec).

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language: chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py main"]
    MAIN --> CLI["src/system/cli_parser.py build_parser"]
    MAIN --> WEB["src/system/cli_webui.py run_webui"]
    MAIN --> CFG["src/system/config.py Config.load"]
    MAIN --> RT["src/system/runtime.py _cli_gate, _make_governor, _make_memory, _make_web_researcher, _run_sandbox, _run_workspace"]
    CFG --> MC["src/system/model_client.py MetaModelAPIClient.client_for_config"]
    RT --> GATE["src/interface/approval.py ApprovalGate.ask"]
    RT --> GOV["src/agentic/governor.py Governor.check"]
    RT --> MEM["src/memory/memory.py Memory"]
    MEM --> STORE["src/memory/stores.py make_store"]
    RT --> SBX["src/capabilities/sandbox.py Sandbox"]
    RT --> RES["src/agentic/research.py Researcher"]
    MAIN --> MODE{"Mode?"}
    MODE -->|"Plan, default"| RUN
    MODE -->|"Execute"| RUN
    MODE -->|"Ask"| IV["src/agentic/interview.py InterviewRunner.start_from_message"]
    MODE -->|"Attached spec sheet"| LSPEC["src/agentic/interview.py InterviewRunner.load_attached_spec"]
    IV --> SPEC["src/agentic/spec.py Spec.verify"]
    LSPEC --> SPEC
    SPEC --> OK{"Spec verified?"}
    OK -->|"no, ask again"| IV
    OK -->|"yes"| RUN["src/agentic/loop.py GoalRunner.run"]
    MC --> RUN
    MEM --> RUN
    SBX --> RUN
    GATE --> RUN
    GOV --> RUN
    RES --> RUN
    RUN --> RECALL["src/agentic/planning.py _memory_context"]
    RECALL --> HIT{"Saved workflow recalled?"}
    HIT -->|"yes"| ADAPT["src/agentic/adapt.py adapt_experience and src/agentic/dag.py DAG.adapt_dag"]
    HIT -->|"no"| PLAN
    ADAPT --> PLAN["src/agentic/planning.py _plan"]
    PLAN --> DAG["src/agentic/dag.py DAG"]
    DAG --> RESEARCH["src/agentic/planning.py _research_and_replan"]
    RES --> RESEARCH
    RESEARCH --> AGAIN{"Replan needed?"}
    AGAIN -->|"yes"| PLAN
    AGAIN -->|"no"| STEPS["src/agentic/dag.py DAG.to_plan_steps"]
    STEPS --> EXEC["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    EXEC --> EX["src/agentic/dag_executor.py DAGExecutor.execute"]
    EX -->|"crash, resume"| RX["src/agentic/dag_executor.py DAGExecutor.resume"]
    RX --> EX
    EX --> TD["src/agentic/tool_dispatch.py ToolDispatchMixin"]
    TD --> TR["src/capabilities/tools.py ToolRegistry.call"]
    TD --> PR["src/capabilities/plugins.py PluginRegistry.call"]
    TR --> SBX
    PR --> SBX
    SBX --> VP["src/agentic/verify.py verify_plan"]
    VP --> MET{"Criteria met?"}
    MET -->|"no, attempts left"| FIX["Repair failed steps only, run_types.py MAX_ATTEMPTS"]
    FIX --> EX
    MET -->|"yes"| ASK{"Consequential live action?"}
    ASK -->|"no"| LIVE
    ASK -->|"yes"| AG["src/interface/approval.py ApprovalGate.ask"]
    AG --> DEC{"Decision?"}
    DEC -->|"approve"| LIVE["Live execution of approved actions only"]
    DEC -->|"reject or timeout, fail closed"| STOP["Run stops, nothing goes live"]
    LIVE --> VP2["src/agentic/verify.py verify_plan"]
    VP2 --> DONE{"Verified?"}
    DONE -->|"no"| RB["Rollback on failure"]
    DONE -->|"yes"| FIN["src/agentic/run_finalization.py RunFinalizationMixin"]
    FIN --> LEARN["src/agentic/dag_store.py DagStore.learn"]
    LEARN --> MEMREC["src/memory/memory.py Memory.record"]
    MEMREC --> NEXT{"Next similar goal?"}
    NEXT -->|"yes"| ADAPT
    NEXT -->|"no"| END(["Run complete"])
```

## How it works

Everything starts at `src/system/main.py`. `main(argv)` parses arguments with `cli_parser.build_parser`, loads `config.Config` from the environment and `.env`, and can hand off to `cli_webui.run_webui` for the browser surface. The runtime helpers in `src/system/runtime.py` build the pieces a run needs: the model client (`model_client.MetaModelAPIClient.client_for_config`), the memory framework (`memory.Memory`, backed by `stores.make_store` over SQLite+FAISS or Qdrant), the `Sandbox`, the `ApprovalGate`, the `Governor` budget caps, and the web researcher.

The mode decides how the goal becomes a spec. Plan mode is the default and goes straight to `GoalRunner.run`. Ask mode runs `InterviewRunner.start_from_message`, an attached spec sheet goes through `load_attached_spec`, and both end at `Spec.verify` — an unverified spec loops back into the interview.

`GoalRunner.run(goal, spec, research_report, live_actions)` then recalls context through `planning._memory_context`. If a saved workflow is recalled, `adapt.adapt_experience` and `DAG.adapt_dag` reshape it for the new goal instead of replaying it. `planning._plan` builds the plan, `dag.DAG` holds it as a dependency graph, and `_research_and_replan` grounds it with `Researcher.research`, looping back to planning when the evidence demands a change. `DAG.to_plan_steps` hands the steps to `plan_run.PlanRunMixin._execute_plan`, which drives `dag_executor.DAGExecutor.execute` (or `resume` after a crash). Tool calls dispatched by `tool_dispatch.ToolDispatchMixin` land in `tools.ToolRegistry.call` or `plugins.PluginRegistry.call`, both of which run inside `Sandbox.run`.

`verify.verify_plan` checks deliverables by code, not by assertion. Failed steps are repaired