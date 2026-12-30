# Architecture

Aidon's goal execution is a single, mostly-linear pipeline with a small number of explicit repair loops. A user's goal enters through `src/system/main.py`, which loads `system/config.py`, builds the model client (`system/model_client.py`), and assembles the run's collaborators through `system/runtime.py`: a `Sandbox`, an `ApprovalGate`, a `Governor` budget object, a lazily-constructed `Memory`, and a web researcher. The mode decision (Plan, Ask, or Execute) happens at the front door: Ask mode routes through `agentic/interview.py` to produce a `Spec` that is verified by `agentic/spec.py` before planning, while Execute mode skips straight to the loop.

The core is `agentic/loop.py: GoalRunner.run`, which composes several mixins. Planning (`agentic/planning.py`) pulls memory context, recalled experiences, and trusted skill text, then produces a `Plan`; `agentic/dag.py` gives that plan a DAG form with validation, topological ordering, and adaptation of past workflows via `agentic/adapt.py`. Execution is coordinated by `agentic/plan_run.py` and `agentic/dag_executor.py`, which dispatch each step through `capabilities/tools.py` into `capabilities/sandbox.py`, checkpointing so a crashed run can resume.

Two gates make the run safe rather than merely autonomous. `agentic/verify.py` checks deliverables by code, and `interface/approval.py` puts a human in front of every consequential live action, failing closed on timeout. Failed steps are repaired a bounded number of times, and a failed plan is re-planned rather than retried forever.

Finally, `agentic/run_finalization.py` persists the outcome: `agentic/dag_store.py` learns the DAG for reuse against similar goals, `memory/memory.py` records episodes, and `capabilities/skill_lifecycle.py` tracks skill promotion, with `agentic/learn_cycle.py` running idle consolidation over that library.

## Diagram

```mermaid
flowchart TD
    USER["User goal: chat, WhatsApp, Slack, or CLI"]
    MAIN["src/system/main.py: main(argv)"]
    PARSER["src/system/cli_parser.py: build_parser"]
    CONFIG["src/system/config.py: Config.load"]
    MODEL["src/system/model_client.py: ModelClient.client_for_config"]
    RT["src/system/runtime.py: _make_governor, _make_memory, _make_web_researcher, _run_sandbox, _cli_gate"]
    MODE{"Which mode?"}
    INTERVIEW["src/agentic/interview.py: InterviewRunner.start_from_message"]
    SPEC["src/agentic/spec.py: Spec.verify"]
    SPECOK{"Spec verified?"}
    GR["src/agentic/loop.py: GoalRunner.run"]

    MEM["src/memory/memory.py: Memory.recall_both, conversation_context"]
    STORE["src/memory/stores.py: make_store"]
    RESEARCH["src/agentic/research.py: Researcher.research"]
    SKILLS["src/capabilities/plugins.py: PluginRegistry.skill_texts, tool_names"]
    PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    RESEARCHED{"Research changes the plan?"}
    REPLAN["src/agentic/planning.py: PlanningMixin._research_and_replan"]

    DAG["src/agentic/dag.py: DAG.validate_strict, topological_order, to_plan_steps"]
    ADAPT["src/agentic/adapt.py: adapt_experience"]
    EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    DAGE["src/agentic/dag_executor.py: DAGExecutor.execute, resume"]
    TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    SBX["src/capabilities/sandbox.py: Sandbox.run"]
    RES{"SandboxResult.ok?"}
    REPAIR["Repair failed step: MAX_ATTEMPTS"]
    VPLAN["src/agentic/verify.py: verify_plan, check_criterion"]
    VOK{"Deliverables verified?"}
    GATE["src/interface/approval.py: ApprovalGate.ask"]
    DEC{"Decision: approve or reject?"}
    LIVE["Live execution of approved steps"]
    V2["src/agentic/verify.py: verify_plan"]
    RB{"Verified after live run?"}
    ROLL["Rollback: plan_is_reversible"]
    FAIL["RunReport: failed"]
    FINAL["src/agentic/run_finalization.py"]
    DS["src/agentic/dag_store.py: DagStore.learn"]
    MEMW["src/memory/memory.py: record_episodic, promote_to_ltm"]
    SL["src/capabilities/skill_lifecycle.py: record_success, record_failure"]
    GOV["src/agentic/governor.py: Governor.check, record"]
    LEARN["src/agentic/learn_cycle.py: run_learn_cycle"]

    USER --> MAIN
    MAIN --> PARSER
    MAIN --> CONFIG
    MAIN --> MODEL
    MAIN --> RT
    RT --> GR
    MODEL --> GR
    MAIN --> MODE
    MODE -->|"Ask"| INTERVIEW
    MODE -->|"Plan or Execute"| GR
    INTERVIEW --> SPEC
    SPEC --> SPECOK
    SPECOK -->|"yes"| GR
    SPECOK -->|"no: more questions"| INTERVIEW
    GR --> MEM
    MEM --> STORE
    GR --> RESEARCH
    GR --> SKILLS
    SKILLS --> PLAN
    MEM --> PLAN
    RESEARCH --> PLAN
    PLAN --> DAG
    DAG --> EXEC
    EXEC --> DAGE
    DAGE --> TOOLS
    TOOLS --> SBX
    SBX --> RES
    RES -->|"yes"| DAGE
    RES -->|"no"| REPAIR
    REPAIR --> TOOLS
    REPAIR -->|"attempts exhausted"| FAIL
    DAGE -->|"all steps done"| VPLAN
    VPLAN --> VOK
    VOK -->|"yes"| GATE
    VOK -->|"no"| PLAN
    GATE --> DEC
    DEC -->|"approve"| LIVE
    DEC -->|"reject or timeout"| PLAN
    LIVE --> V2
    V2 --> RB
    RB -->|"yes"| FINAL
    RB -->|"no"| ROLL
    ROLL --> FAIL
    FINAL --> DS
    FINAL --> MEMW
    FINAL --> SL
    MEMW -->|"recalled for the next goal"| ADAPT
    ADAPT --> DAG
    SL --> GOV
    GOV --> LEARN
```

## Notes on the loops

Three cycles are load-bearing. The repair loop re-dispatches only the failed step through `ToolRegistry.call`, bounded by `MAX_ATTEMPTS` from `run_types`. Verification failure returns to `PlanningMixin._plan` rather than retrying the same work, which is what `MAX_PLAN_REPAIRS` caps. Rejection or timeout at `ApprovalGate.ask` also returns to planning, so the approval card is the only place the run can be sent back without executing anything live.

Recall and adaptation are the reuse path: `Memory` surfaces past episodes, `adapt_experience` rewrites a stored workflow for the new goal, and `DAG.adapt_dag` folds it into the current plan, which is why a similar goal can skip most of the planning cost.