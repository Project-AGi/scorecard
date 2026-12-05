# Architecture

Aidon turns one plain-language goal into a verified result by running a single, fixed run order inside `src/`. This document describes that goal-execution flow and the components that participate in it.

## Diagram

```mermaid
flowchart TD
    U["User goal in chat, WhatsApp, Slack, or on the CLI"] --> MAIN["src/system/main.py : main"]
    MAIN --> CFG["src/system/config.py : Config.load"]
    CFG --> RT["src/system/runtime.py : _make_memory, _make_governor, _cli_gate, _run_sandbox, _network_available"]
    CFG --> MC["src/system/model_client.py : MetaModelAPIClient.client_for_config"]
    RT --> GATE["src/interface/approval.py : ApprovalGate"]
    RT --> GOV["src/agentic/governor.py : Governor"]
    RT --> MEM["src/memory/memory.py : Memory"]
    MEM --> STORE["src/memory/stores.py : make_store, SQLite+FAISS or Qdrant"]
    RT --> SBX["src/capabilities/sandbox.py : Sandbox"]
    MC --> RUN["src/agentic/loop.py : GoalRunner.run"]
    GATE --> RUN
    GOV --> RUN
    MEM --> RUN
    SBX --> RUN
    RUN --> GCHECK{"Governor.check : caps exceeded?"}
    GCHECK -->|"yes, fail closed"| STOP["RunReport, no live action"]
    GCHECK -->|"no"| MODE{"Goal mode"}
    MODE -->|"Ask"| IV["src/agentic/interview.py : InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| ATT["src/agentic/interview.py : InterviewRunner.load_attached_spec"]
    MODE -->|"Plan, the default"| MEMCTX
    MODE -->|"Execute"| MEMCTX
    IV --> SPEC["src/agentic/spec.py : Spec.verify"]
    ATT --> SPEC
    SPEC --> SV{"Spec verified?"}
    SV -->|"no, interview again"| IV
    SV -->|"yes"| SAVE["src/agentic/interview.py : InterviewRunner._save_spec"]
    SAVE --> MEMCTX
    MEMCTX["src/agentic/planning.py : PlanningMixin._memory_context"] --> RECALL["src/memory/memory.py : Memory.recall_both"]
    RECALL --> RDEC{"Research needed?"}
    RDEC -->|"yes"| RES["src/agentic/research.py : Researcher.research"]
    RES --> RREP["src/agentic/research.py : ResearchReport with sources"]
    RDEC -->|"no"| PDEC
    RREP --> PDEC{"Reusable past workflow?"}
    PDEC -->|"yes"| ADAPT["src/agentic/adapt.py : adapt_experience"]
    ADAPT --> DAG["src/agentic/dag.py : DAG.adapt_dag and DAG.to_plan_steps"]
    PDEC -->|"no"| PLAN["src/agentic/planning.py : PlanningMixin._plan"]
    DAG --> EXEC
    PLAN --> EXEC
    EXEC["src/agentic/plan_run.py : PlanRunMixin._execute_plan"] --> DX["src/agentic/dag_executor.py : DAGExecutor.execute or resume"]
    DX --> NEEDS{"New tool or skill required?"}
    NEEDS -->|"yes"| PLUG["src/capabilities/plugins.py : PluginRegistry.adopt and preflight_plugin"]
    PLUG --> SCAN{"Scan clean and human approved?"}
    SCAN -->|"no"| DROP["Plugin not adopted"]
    SCAN -->|"yes"| COMMIT["src/capabilities/plugins.py : commit_plugin"]
    COMMIT --> LIFE["src/capabilities/skill_lifecycle.py : LifecycleStore.record_success or record_failure"]
    LIFE --> TOOLS
    NEEDS -->|"no"| TOOLS["src/capabilities/tools.py : ToolRegistry.call"]
    TOOLS --> SB["src/capabilities/sandbox.py : Sandbox.run in the isolated workdir"]
    SB --> VER["src/agentic/verify.py : verify_plan over deliverables and criteria"]
    VER --> VDEC{"All criteria met?"}
    VDEC -->|"no, attempts left under MAX_ATTEMPTS"| FIX["Repair only the failed step"]
    FIX --> DX
    VDEC -->|"yes"| ASK["src/interface/approval.py : ApprovalGate.ask"]
    ASK --> ADEC{"Human decision"}
    ADEC -->|"reject or timeout, fail closed"| STOP
    ADEC -->|"approve"| LIVE["Live execution of approved actions only"]
    LIVE --> LVER["src/agentic/verify.py : verify_plan, rollback on failure"]
    LVER --> FIN["src/agentic/loop.py : RunFinalizationMixin"]
    FIN --> DS["src/agentic/dag_store.py : DagStore.learn"]
    FIN --> MEMO["src/memory/memory.py : Memory.record_episodic and promote_to_ltm"]
    FIN --> GREC["src/agentic/governor.py : Governor.record"]
    MEMO --> NEXT["Next similar goal reuses and adapts the stored workflow"]
    NEXT --> ADAPT
    DS --> NEXT
    GREC --> REP2["src/system/main.py : format_run_stats"]
    STOP --> REP2
```

## How it works

`src/system/main.py` parses the command line, loads `Config` from `src/system/config.py`, and asks `src/system/runtime.py` to assemble the run: memory via `_make_memory`, caps via `_make_governor`, the human gate via `_cli_gate`, the execution surface via `_run_sandbox` or `_run_workspace`, and network reachability via `_network_available`. `MetaModelAPIClient.client_for_config` in `src/system/model_client.py` supplies the single `ModelClient` interface that every agentic phase calls, so the same prompts work against any configured model.

Those parts are handed to `GoalRunner` in `src/agentic/loop.py`. The runner first consults `Governor.check`, which fails closed when call, token, or learn caps are exceeded. It then branches on mode. Ask mode drives `InterviewRunner.start_from_message` and loops until `Spec.verify` is satisfied, or an attached sheet is parsed by `parse_spec_sheet`; Plan mode is the default and Execute mode runs straight through.

Planning recalls first: `PlanningMixin._memory_context` calls `Memory.recall_both`, which is served by the store returned from `make_store` in `src/memory/stores.py` (SQLite+FAISS preferred, Qdrant fallback). If facts are still missing, `Researcher.research` returns a `ResearchReport` whose claims carry sources. A reusable past workflow is adapted with `adapt_experience` and `DAG.adapt_dag`, then flattened by `to_plan_steps`; otherwise `PlanningMixin._plan` builds a fresh plan of steps, deliverables, and criteria.

Execution runs through `PlanRunMixin._execute_plan` and `DAGExecutor.execute` or `resume`, dispatching each step through `ToolRegistry.call` into `Sandbox.run`, which executes inside an isolated workdir. `verify_plan` in `src/agentic/verify.py` decides correctness by code, not by assertion. Failed steps are repaired in place and re-executed, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`; only after verification passes does `ApprovalGate.ask` present the single decision card, which fails closed on timeout or rejection. Approved work is then run live, verified again, and rolled back on failure.

Finally, run finalization learns: `DagStore.learn` persists the workflow for recall and adaptation on the next similar goal, `Memory.record_episodic` and `promote_to_ltm` keep the episode, and `Governor.record` closes the accounting before `format_run_stats` reports the run.