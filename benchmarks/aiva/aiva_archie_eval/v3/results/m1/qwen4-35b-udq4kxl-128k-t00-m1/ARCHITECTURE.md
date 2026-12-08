# Architecture

Aidon's goal execution is a single pipeline that starts at the command line and ends with a persisted, learned result. `src/system/main.py` parses the goal, loads `Config` from the Aidon home, and asks `src/system/runtime.py` to build the run's collaborators: a lazily constructed `Memory`, a `Sandbox`, an `ApprovalGate`, a `Governor`, and a web `Researcher`. Those collaborators are handed to `GoalRunner` in `src/agentic/loop.py`, which owns the run.

`GoalRunner` first resolves how the goal will be specified. Plan mode is the default; Ask mode runs `InterviewRunner`, which drives a chat interview and validates the result through `Spec.verify` or `parse_spec_sheet`, looping until the spec is complete; an attached spec sheet is loaded directly; Execute mode skips the interview.

Planning happens in `PlanningMixin._plan`, which pulls memory context, trusted skill text from `PluginRegistry`, and model output from `ModelClient`, then optionally runs `Researcher.research` and replans when the evidence does not support the draft. The plan is expressed as a `DAG`, which can be recalled from experience and adapted by `adapt_experience` or `DagStore`.

`PlanRunMixin._execute_plan` coordinates execution: `DAGExecutor` walks the graph with checkpoints, `ToolRegistry` and `PluginRegistry` dispatch tool calls, and `Sandbox.run` executes commands in an isolated workdir. `verify_plan` checks deliverables by code, failed steps are repaired within `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`, and nothing live happens until `ApprovalGate.ask` returns a `Decision` — which fails closed on timeout.

Finally the run is learned: the DAG is saved with `DagStore.learn`, episodes are recorded and promoted in `Memory`, skill states are updated in `LifecycleStore`, and `run_learn_cycle` performs idle consolidation under the `Governor`'s caps.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language"] --> MAIN["src/system/main.py<br/>main(argv)"]
    MAIN --> CFG["src/system/config.py<br/>Config.load(home)"]
    MAIN --> RT["src/system/runtime.py<br/>_make_memory / _run_sandbox / _cli_gate / _make_governor / _make_web_researcher"]
    RT --> MEM["src/memory/memory.py<br/>Memory, wrapped by _LazyMemory"]
    MEM --> STORES["src/memory/stores.py<br/>make_store: SQLiteFaissStore / QdrantStore / SQLiteStore"]
    RT --> SBX["src/capabilities/sandbox.py<br/>Sandbox"]
    RT --> GATE["src/interface/approval.py<br/>ApprovalGate"]
    RT --> GOV["src/agentic/governor.py<br/>Governor"]
    RT --> RES["src/agentic/research.py<br/>Researcher"]
    MAIN --> RUNNER["src/agentic/loop.py<br/>GoalRunner"]

    RUNNER --> MODE{"Mode selected"}
    MODE -->|"Ask"| IV["src/agentic/interview.py<br/>InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| IVS["src/agentic/interview.py<br/>InterviewRunner.load_attached_spec"]
    MODE -->|"Plan default or Execute"| PLAN
    IV --> SPEC["src/agentic/spec.py<br/>Spec.verify / parse_spec_sheet"]
    IVS --> SPEC
    SPEC --> SPECOK{"Spec verified"}
    SPECOK -->|"no, ask again"| IV
    SPECOK -->|"yes"| PLAN

    PLAN["src/agentic/planning.py<br/>PlanningMixin._plan"]
    PLAN --> MC["src/system/model_client.py<br/>ModelClient.chat / chat_response"]
    PLAN --> RECALL["src/memory/memory.py<br/>Memory.recall_both / conversation_context"]
    PLAN --> SKILLS["src/capabilities/plugins.py<br/>PluginRegistry.skill_texts / tool_names"]
    PLAN --> NEEDRES{"Research needed"}
    NEEDRES -->|"yes"| RESR["src/agentic/research.py<br/>Researcher.research"]
    RESR --> RESOK{"Evidence supports the plan"}
    RESOK -->|"no, replan"| PLAN
    RESOK -->|"yes"| DAG
    NEEDRES -->|"no"| DAG

    DAG["src/agentic/dag.py<br/>DAG / DAGNode / to_plan_steps"]
    DAG --> MATCH{"Saved workflow matches"}
    MATCH -->|"yes"| STORE["src/agentic/dag_store.py<br/>DagStore.get / list_dags"]
    STORE --> ADAPT["src/agentic/adapt.py<br/>adapt_experience"]
    ADAPT --> MC
    ADAPT --> DAG
    MATCH -->|"no"| EXEC

    EXEC["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan"]
    EXEC --> EX["src/agentic/dag_executor.py<br/>DAGExecutor.execute / execute_parallel / resume"]
    EXEC --> TOOLS["src/capabilities/tools.py<br/>ToolRegistry.call"]
    TOOLS --> SBX
    EXEC --> PLUG["src/capabilities/plugins.py<br/>PluginRegistry.call"]
    PLUG --> SBX
    SBX --> SBOK{"Step succeeded"}
    SBOK -->|"no, attempts remain"| REPAIR["src/agentic/planning.py<br/>PlanningMixin._plan with failure context"]
    REPAIR --> DAG
    SBOK -->|"yes"| VERIFY

    VERIFY["src/agentic/verify.py<br/>verify_plan / check_criterion"]
    VERIFY --> VOK{"All criteria met"}
    VOK -->|"no, repairs remain"| REPAIR
    VOK -->|"yes"| ASKGATE

    ASKGATE["src/interface/approval.py<br/>ApprovalGate.ask"]
    GATE --> ASKGATE
    ASKGATE --> DEC{"Decision"}
    DEC -->|"timeout, fail closed"| STOP["Run stops, nothing goes live"]
    DEC -->|"reject"| STOP
    DEC -->|"approve"| LIVE["Live execution of approved actions only"]
    LIVE --> SBX
    LIVE --> VFILES["src/agentic/file_versions.py<br/>versioned writes and rollback"]
    LIVE --> LIVEV["src/agentic/verify.py<br/>verify_plan"]
    LIVEV --> LOK{"Live verification passed"}
    LOK -->|"no"| VFILES
    LOK -->|"yes"| LEARN

    LEARN["src/agentic/dag_store.py<br/>DagStore.learn"]
    LEARN --> MEMREC["src/memory/memory.py<br/>Memory.record_episodic / promote_to_ltm"]
    LEARN --> LIFE["src/capabilities/skill_lifecycle.py<br/>LifecycleStore.record_success"]
    LIFE --> GOVREC["src/agentic/governor.py<br/>Governor.record"]
    MEMREC --> MEM
    GOVREC --> GOV

    IDLE["Idle cycle<br/>run_learn_cycle(home, sandbox, governor_check, max_per_day)"] --> LIFE
    IDLE --> GOV

    ACQ["src/capabilities/plugins.py<br/>preflight_plugin / scan_plugin"] --> ASKAPPROVAL["src/capabilities/plugins.py<br/>ask_plugin_approval"]
    ASKAPPROVAL --> GATE
    ASKAPPROVAL --> COMMIT["src/capabilities/plugins.py<br/>commit_plugin / PluginRegistry.adopt"]
    COMMIT --> LIFE
    COMMIT --> PLUG
    RUNNER -->|"capability gap during the run"| ACQ

    RUNNER --> BUD{"Governor budget allows more work"}
    GOV --> BUD
    BUD -->|"no"| STOP
    BUD -->|"yes"| EXEC
```

## How it works

**Entry and runtime construction.** `main(argv)` in `src/system/main.py` is the only entry point shown in the snapshot. It builds a `Config` from the Aidon home and environment, then uses `src/system/runtime.py` to assemble the run: `_make_memory` and `_LazyMemory` defer memory construction, `_run_sandbox` and `_run_workspace` produce the `Sandbox`, `_cli_gate` produces the `ApprovalGate`, `_make_governor` produces the `Governor`, and `_make_web_researcher` / `make_deep_researcher` produce the `Researcher`. All of these are passed into `GoalRunner`, whose constructor also accepts `plugins`, `budget`, `trace`, `run_control`, `mode`, `resume_plan`, and `clef_client`.

**Specification.** `GoalRunner.run(goal, spec, research_report, live_actions)` takes an already-resolved spec when one exists. Otherwise `InterviewRunner` conducts the interview and `Spec.verify` / `parse_spec_sheet` decide whether the spec is complete; an incomplete spec loops back into the interview rather than into planning.

**Planning and recall.** `PlanningMixin._plan` assembles the plan from memory context (`Memory.recall_both`, `conversation_context`), trusted skill text (`PluginRegistry.skill_texts`), and model output (`ModelClient.chat`). `_research_and_replan` can invoke `Researcher.research`, and when the evidence does not support the draft the flow returns to `_plan` with failure or research context, bounded by `MAX_REPLANS` and `MAX_PLAN_REPAIRS`.

**DAG and adaptation.** Plans are represented as `DAG` and `DAGNode` objects, converted to plan steps with `to_plan_steps`. A matching saved workflow is fetched from `DagStore` and adapted by `adapt_experience` (which uses `DAG.adapt_dag` and `dag_from_experience`) instead of being replayed blindly.

**Execution, verification, repair.** `PlanRunMixin._execute_plan` drives `DAGExecutor`, which checkpoints node results so a run can `resume`. Tool calls go through `ToolRegistry.call` or `PluginRegistry.call` and land in `Sandbox.run`, which returns a `SandboxResult`. `verify_plan` and `check_criterion` judge deliverables by reading files, not by trusting model claims. Failed steps are repaired and re-run within `MAX_ATTEMPTS`.

**Approval and live action.** `ApprovalGate.ask` presents one decision card before anything live. A `Decision` of approve releases only the approved actions; reject or a timeout stops the run, because the gate fails closed. Live work is verified again, with versioned writes available for rollback.

**Learning.** Successful runs are persisted through `DagStore.learn`, episodic memory through `Memory.record_episodic` and `promote_to_ltm`, and skill state through `LifecycleStore.record_success` / `record_failure` / `record_learn`. `run_learn_cycle` performs idle consolidation, and `Governor.check` / `record` cap calls, tokens, and learns per conversation, failing closed when the budget is exhausted.