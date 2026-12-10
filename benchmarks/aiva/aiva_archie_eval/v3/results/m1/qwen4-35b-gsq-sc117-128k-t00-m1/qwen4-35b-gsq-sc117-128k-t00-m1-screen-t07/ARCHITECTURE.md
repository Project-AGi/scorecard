# Architecture

Aidon executes one plain-language goal end to end: intake, research, planning as a DAG, sandboxed execution, code-based verification, a single human approval before anything live, and a learn step that persists the DAG and skills for the next similar goal.

## Diagram

```mermaid
flowchart TD
    USER["User goal in chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py: main(argv)"]
    MAIN --> PARSER["src/system/cli_parser.py: build_parser"]
    MAIN --> CFG["src/system/config.py: Config.load"]
    CFG --> RT["src/system/runtime.py: _make_memory, _make_governor, _cli_gate, _run_sandbox, _run_workspace, _make_web_researcher"]
    RT --> MEM["src/memory/memory.py: Memory over SQLite+FAISS or Qdrant"]
    RT --> GOV["src/agentic/governor.py: Governor.check"]
    RT --> GATE["src/interface/approval.py: ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox"]
    RT --> MODEL["src/system/model_client.py: MetaModelAPIClient.client_for_config"]
    MAIN --> WEBUI["src/interface/cli_webui.py: run_webui"]
    MODEL --> GR["src/agentic/loop.py: GoalRunner"]
    MEM --> GR
    GOV --> GR
    GATE --> GR
    SBX --> GR
    GR --> MODE{"Which mode?"}
    MODE -->|"Ask mode"| INT["src/agentic/interview.py: InterviewRunner.start_from_message"]
    INT --> INTREPLY["InterviewRunner._reply via ModelClient.chat"]
    INTREPLY --> SPEC["src/agentic/spec.py: Spec.verify"]
    SPEC --> SPECOK{"Spec verified?"}
    SPECOK -->|"no, ask more questions"| INT
    SPECOK -->|"yes"| SPECOUT["InterviewRunner._save_spec"]
    MODE -->|"attached spec sheet"| PARSE["src/agentic/spec.py: parse_spec_sheet"]
    PARSE --> LOAD["src/agentic/interview.py: InterviewRunner.load_attached_spec"]
    LOAD --> SPECOUT
    MODE -->|"Execute mode"| RESEARCH
    SPECOUT --> RESEARCH["src/agentic/research.py: Researcher.research"]
    RT --> DRES["src/system/runtime.py: make_deep_researcher"]
    DRES --> DRE["src/agentic/deep_research.py"]
    RESEARCH --> RREP["src/agentic/research.py: ResearchReport with Sources"]
    DRE --> RREP
    MEM --> MREC["src/agentic/planning.py: _memory_context and Memory.recall_both"]
    RREP --> PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    MREC --> PLAN
    SPECOUT --> PLAN
    PLAN --> REPLAN{"Research gaps found?"}
    REPLAN -->|"yes, up to MAX_REPLANS"| RESEARCH
    REPLAN -->|"no"| POUT["src/agentic/run_types.py: Plan and Step"]
    MEM --> SIM{"Similar saved workflow recalled?"}
    SIM -->|"yes"| ADAPT["src/agentic/adapt.py: adapt_experience"]
    ADAPT --> DAG["src/agentic/dag.py: DAG"]
    SIM -->|"no"| PLAN
    POUT --> DAG
    DAG --> DAGV{"DAG.validate or validate_strict"}
    DAGV -->|"invalid"| PLAN
    DAGV -->|"valid"| TOPS["src/agentic/dag.py: topological_order and to_plan_steps"]
    TOPS --> PRUN["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    GOV --> BUDGET{"Within call, token, and learn caps?"}
    PRUN --> BUDGET
    BUDGET -->|"over cap, fail closed"| FINAL
    BUDGET -->|"ok"| EXEC["src/agentic/dag_executor.py: DAGExecutor.execute or execute_parallel"]
    EXEC --> TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    TOOLS --> SBX
    SBX --> SRES{"SandboxResult.ok()?"}
    SRES -->|"failed, attempts below MAX_ATTEMPTS"| REPAIR["src/capabilities/repair.py"]
    REPAIR --> EXEC
    SRES -->|"transient crash"| RESUME["src/agentic/dag_executor.py: resume from checkpoints"]
    RESUME --> EXEC
    SRES -->|"ok"| VERIFY["src/agentic/verify.py: verify_plan"]
    VERIFY --> VOPT{"Model verifier or critic wanted?"}
    VOPT -->|"yes"| VM["src/agentic/verifier_model.py"]
    VM --> VOK{"Criteria met?"}
    VOPT -->|"no"| VOK
    VOK -->|"no"| REPAIRQ{"Plan repairs left?"}
    REPAIRQ -->|"yes, up to MAX_PLAN_REPAIRS"| PLAN
    REPAIRQ -->|"no"| REPORT["src/agentic/run_types.py: RunReport"]
    VOK -->|"yes"| LIVEQ{"Live actions required?"}
    LIVEQ -->|"no"| FINAL["src/agentic/run_finalization.py: RunFinalizationMixin"]
    LIVEQ -->|"yes"| ASK["src/interface/approval.py: ApprovalGate.ask"]
    ASK --> DEC{"Decision"}
    DEC -->|"timeout, fail closed"| FINAL
    DEC -->|"reject"| FINAL
    DEC -->|"approve"| LIVE["src/agentic/plan_execution.py: PlanExecutionMixin live run"]
    LIVE --> LOK{"Live verification ok?"}
    LOK -->|"no"| ROLL["rollback when plan_is_reversible"]
    ROLL --> FINAL
    LOK -->|"yes"| FINAL
    REPORT --> FINAL
    FINAL --> LEARN["src/agentic/dag_store.py: DagStore.learn"]
    LEARN --> MEM
    FINAL --> SKILL["src/capabilities/skill_lifecycle.py: LifecycleStore.record_success"]
```

## How it works

`src/system/main.py` is the single entry point. It parses arguments with `cli_parser.build_parser`, loads `Config` from the environment and `.env`, and then uses `system/runtime.py` to assemble everything the run needs: a `Memory` instance (SQLite+FAISS, falling back to Qdrant or plain SQLite), a `Governor` for call/token/learn caps, an `ApprovalGate`, a `Sandbox`, and a web researcher. The model client is constructed from configuration and handed to `agentic.loop.GoalRunner`, which is the core loop.

The mode decision happens first. Plan mode is the default. Ask mode runs `InterviewRunner`, which asks questions in chat, verifies the resulting `Spec`, and loops until the spec passes or the question budget runs out. An attached spec sheet is parsed and loaded instead of interviewed. Research then runs through `Researcher.research` (and deep research when enabled), producing a `ResearchReport` whose facts carry sources.

Planning combines that research, memory recall, and failure lessons into a `Plan`, then expresses it as a `DAG`. If a similar saved workflow is recalled, `adapt_experience` adapts it rather than planning from scratch. The DAG is validated, topologically ordered, and converted to plan steps.

Execution is where the safety properties live. The `Governor` fails closed when caps are exceeded. `DAGExecutor` runs nodes (sequentially or in parallel), checkpoints each node so a transient crash can resume, and retries failed steps up to `MAX_ATTEMPTS` with repair. `verify_plan` then checks deliverables by code, optionally with a model second opinion. Failed verification replans up to `MAX_PLAN_REPAIRS`; otherwise a `RunReport` is produced.

Only after verification does the `ApprovalGate` ask the human, and it fails closed on timeout. Approved live work runs through `PlanExecutionMixin`, with rollback when the plan is reversible. Finally, `RunFinalizationMixin` persists the DAG into the `DagStore` and records skill outcomes, so the next similar goal reuses and adapts instead of re-planning.