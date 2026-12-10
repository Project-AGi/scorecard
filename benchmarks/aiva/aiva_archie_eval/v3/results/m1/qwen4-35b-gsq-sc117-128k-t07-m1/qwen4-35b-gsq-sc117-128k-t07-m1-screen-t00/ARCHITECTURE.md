# Architecture

Aidon is a single-process agent whose goal-execution path runs from `src/system/main.py` through `src/agentic/loop.py` and back out through verification, human approval, and learning. The design principle visible in the snapshot is that every consequential transition is gated by code or by a human: work runs in a `Sandbox` before anything is considered done, `verify_plan` checks deliverables by reading them rather than trusting the model, `ApprovalGate.ask` must return a `Decision` before live actions, and `Governor` caps calls, tokens, and learns fail-closed.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language"] --> MAIN["src/system/main.py: main(argv)"]
    MAIN --> CLI["src/system/cli_parser.py: build_parser"]
    MAIN --> CFG["src/system/config.py: Config.load(home)"]
    CLI --> MODESEL{"Mode selection"}
    MODESEL -->|"Plan mode, default"| GR
    MODESEL -->|"Execute mode"| GR
    MODESEL -->|"Ask mode"| IV["src/agentic/interview.py: InterviewRunner.start_from_message"]
    MODESEL -->|"attached spec sheet"| SPEC["src/agentic/spec.py: parse_spec_sheet and Spec.verify"]
    IV --> SPEC
    SPEC --> GR["src/agentic/loop.py: GoalRunner.run(goal, spec, research_report, live_actions)"]

    MAIN --> RT["src/system/runtime.py: _make_memory, _make_governor, _cli_gate, _run_sandbox, _make_web_researcher"]
    RT --> MEM["src/memory/memory.py: Memory"]
    RT --> GOV["src/agentic/governor.py: Governor"]
    RT --> GATE["src/interface/approval.py: ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox"]
    RT --> MODEL["src/system/model_client.py: ModelClient"]

    GR --> MEM
    GR --> PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    PLAN --> MEM
    PLAN --> RES["src/agentic/research.py: Researcher.research"]
    RES --> PLAN
    PLAN --> REPLAN{"Replan needed?"}
    REPLAN -->|"yes, within MAX_REPLANS"| PLAN
    REPLAN -->|"no"| DAG["src/agentic/dag.py: DAG and DAGNode"]
    DAG --> STEPS["DAG.to_plan_steps"]
    STEPS --> EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]

    EXEC --> DISPATCH["src/agentic/tool_dispatch.py: ToolDispatchMixin"]
    DISPATCH --> TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    TOOLS --> SBX
    SBX --> RESULT["SandboxResult.ok"]
    RESULT --> STEPOK{"Step succeeded?"}
    STEPOK -->|"no"| RETRY{"attempts below MAX_ATTEMPTS?"}
    RETRY -->|"yes"| DISPATCH
    RETRY -->|"no"| REPAIRQ{"plan repair budget, MAX_PLAN_REPAIRS"}
    REPAIRQ -->|"yes"| PLAN
    REPAIRQ -->|"no"| FAIL["RunReport: failed"]

    STEPOK -->|"yes"| VERIFY["src/agentic/verify.py: verify_plan(workdir, deliverables, criteria)"]
    VERIFY --> VEROK{"Verified by code?"}
    VEROK -->|"no"| REPAIRQ
    VEROK -->|"yes"| NEEDTOOL{"New tool or skill needed?"}
    NEEDTOOL -->|"yes"| PLUG["src/capabilities/plugins.py: PluginRegistry.adopt"]
    PLUG --> SCAN["src/capabilities/plugins.py: preflight_plugin and scan_plugin"]
    SCAN --> PGATE["src/interface/approval.py: ask_plugin_approval"]
    PGATE --> COMMIT["src/capabilities/plugins.py: commit_plugin"]
    COMMIT --> TOOLS
    NEEDTOOL -->|"no"| APPROVAL

    APPROVAL["src/interface/approval.py: ApprovalGate.ask(kind, title, body)"] --> DEC{"Decision"}
    DEC -->|"approve"| LIVE["src/capabilities/execution.py: live execution of approved actions"]
    DEC -->|"reject"| STOP["Run stopped, nothing goes live"]
    DEC -->|"timeout, fail closed"| STOP
    LIVE --> LIVEOK{"Live verification passed?"}
    LIVEOK -->|"no"| ROLLBACK["rollback, plan_is_reversible"]
    ROLLBACK --> FAIL
    LIVEOK -->|"yes"| FINAL["src/agentic/run_finalization.py: RunFinalizationMixin"]

    FINAL --> DS["src/agentic/dag_store.py: DagStore.learn(goal, nodes)"]
    FINAL --> MEMREC["src/memory/memory.py: Memory.record_episodic and promote_to_ltm"]
    FINAL --> SKILL["src/capabilities/skill_lifecycle.py: LifecycleStore.record_success"]
    FINAL --> GREC["src/agentic/governor.py: Governor.record"]

    DS --> ADAPT["src/agentic/adapt.py: adapt_experience"]
    ADAPT --> GR
```

## How it works

`main(argv)` parses the command line, loads `Config` from the Aidon home, and builds the runtime through `src/system/runtime.py`: a lazily constructed `Memory`, a `Governor`, an `ApprovalGate` (`_cli_gate` or `_scheduled_gate`), a `Sandbox` (`_run_sandbox` or `_run_workspace`), and a web researcher. Those objects are injected into `GoalRunner`, which is the only component that drives a run.

Mode selection happens before planning. Plan mode is the default and goes straight to `GoalRunner.run`. Ask mode runs `InterviewRunner.start_from_message`, which fills placeholders in a `Spec` and calls `Spec.verify`; an attached spec sheet is parsed by `parse_spec_sheet` instead. Either way the run receives a verified `Spec`.

Inside the run, `PlanningMixin._plan` composes the plan from memory context (`Memory.recall_both`), research context from `Researcher.research`, failure lessons, and trusted skill text. The result is expressed as a `DAG` of `DAGNode`s with dependencies and acceptance criteria, flattened by `to_plan_steps` and handed to `PlanRunMixin._execute_plan`. Steps are dispatched through `ToolDispatchMixin` into `ToolRegistry.call`, which executes in the `Sandbox`; `SandboxResult.ok` decides whether a step passed. Failures retry up to `MAX_ATTEMPTS`, then consume `MAX_PLAN_REPAIRS` and loop back into planning. Verification is code-based: `verify_plan` reads deliverables from the workdir and checks criteria, with an optional model second opinion that is off by default.

Only after verification does `ApprovalGate.ask` present one decision card. Approval, rejection, and timeout all terminate differently, and timeout fails closed. Approved actions execute live, are verified again, and roll back if `plan_is_reversible`. Finalization persists the DAG via `DagStore.learn`, records episodic memory, updates skill lifecycle state, and records governor usage. On the next similar goal, `adapt_experience` adapts the saved workflow instead of replanning from scratch.