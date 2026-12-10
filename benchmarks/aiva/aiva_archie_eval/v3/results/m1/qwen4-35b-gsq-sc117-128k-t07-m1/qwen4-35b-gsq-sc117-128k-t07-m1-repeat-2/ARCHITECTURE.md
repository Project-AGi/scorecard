# Architecture

Aidon is a single-goal autonomous agent: a user states a goal in plain language, and Aidon turns it into a verified, sandbox-tested, human-approved run. The architecture is a linear pipeline with a few bounded repair loops, all orchestrated by one object, `GoalRunner` in `src/agentic/loop.py`.

## Diagram

```mermaid
flowchart TD
    U["User goal: chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py: main(argv)"]
    MAIN --> CFG["src/system/config.py: Config.load"]
    MAIN --> RT["src/system/runtime.py: _make_memory, _make_governor, _cli_gate, _run_sandbox, _make_web_researcher"]
    RT --> MEM["src/memory/memory.py: Memory"]
    MEM --> STORE["src/memory/stores.py: make_store, SQLite+FAISS or Qdrant"]
    RT --> GOV["src/agentic/governor.py: Governor"]
    RT --> GATE["src/interface/approval.py: ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py: Sandbox"]
    MAIN --> RUNNER["src/agentic/loop.py: GoalRunner"]
    RUNNER --> MC["src/system/model_client.py: ModelClient.chat_response"]
    RUNNER --> GOVCHECK{"Governor.check: within call, token, and learn caps?"}
    GOVCHECK -->|"over cap, fail closed"| STOP["Run stops, no live action"]
    GOVCHECK -->|"within caps"| MODE{"Mode?"}
    MODE -->|"Ask"| INT["src/agentic/interview.py: InterviewRunner.start_from_message"]
    INT --> SPEC["src/agentic/spec.py: Spec.verify"]
    SPEC -->|"placeholders remain"| INT
    SPEC -->|"verified"| RUNNER
    MODE -->|"attached spec sheet"| SHEET["src/agentic/spec.py: parse_spec_sheet"]
    SHEET --> RUNNER
    MODE -->|"Plan, default"| RUNNER
    MODE -->|"Execute"| RUNNER
    RUNNER --> RECALL["src/agentic/planning.py: _memory_context"]
    RECALL --> MEM
    RUNNER --> RES["src/agentic/research.py: Researcher.research"]
    RES --> REP["ResearchReport with sources"]
    REP --> HASW{"Similar saved workflow recalled?"}
    RECALL --> HASW
    HASW -->|"yes"| ADAPT["src/agentic/adapt.py: adapt_experience"]
    ADAPT --> DAGA["src/agentic/dag.py: DAG.adapt_dag"]
    HASW -->|"no"| PLAN["src/agentic/planning.py: _plan"]
    DAGA --> DAG["src/agentic/dag.py: DAG"]
    PLAN --> DAG
    DAG --> STEPS["src/agentic/dag.py: DAG.to_plan_steps"]
    STEPS --> EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    EXEC --> DAGE["src/agentic/dag_executor.py: DAGExecutor.execute or execute_parallel"]
    DAGE --> CKPT{"Checkpoint present for node?"}
    CKPT -->|"yes"| RESUME["src/agentic/dag_executor.py: DAGExecutor.resume"]
    RESUME --> DAGE
    CKPT -->|"no"| TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    TOOLS --> SBX
    TOOLS --> PLUG["src/capabilities/plugins.py: PluginRegistry.call"]
    PLUG --> PREF{"preflight_plugin and adoption_gate approved?"}
    PREF -->|"yes"| COMMIT["src/capabilities/plugins.py: commit_plugin"]
    PREF -->|"no"| SKIP["Tool not adopted for this run"]
    COMMIT --> TOOLS
    DAGE --> VERIFY["src/agentic/verify.py: verify_plan"]
    VERIFY --> OK{"Acceptance criteria met?"}
    OK -->|"no, attempt budget left"| REPAIR["src/capabilities/repair.py"]
    REPAIR --> DAGE
    OK -->|"no, plan repair budget left"| REPLAN["src/agentic/planning.py: _research_and_replan"]
    REPLAN --> PLAN
    OK -->|"yes"| APPROVE{"ApprovalGate.ask returns Decision"}
    GATE --> APPROVE
    APPROVE -->|"approved"| LIVE["Live execution: src/capabilities/execution.py, live.py, outbox.py"]
    APPROVE -->|"rejected or timeout, fail closed"| STOP
    LIVE --> LIVEV["Verify live results, rollback on failure"]
    LIVEV --> FIN["src/agentic/run_finalization.py"]
    FIN --> DSTORE["src/agentic/dag_store.py: DagStore.learn"]
    FIN --> MEMREC["src/memory/memory.py: record_episodic"]
    FIN --> LIFE["src/capabilities/skill_lifecycle.py: record_success or record_failure"]
    FIN --> GOVREC["src/agentic/governor.py: Governor.record"]
    DSTORE --> HASW
```

## How it works

`src/system/main.py` is the only entry point. It parses arguments, loads `Config` from the environment and `.env`, and uses `src/system/runtime.py` to build the run's collaborators: a lazily constructed `Memory`, a file-based `Governor`, an `ApprovalGate`, a `Sandbox`, and a web researcher. Those are handed to `GoalRunner`, which owns the whole goal lifecycle in `run(goal, spec, research_report, live_actions)`.

Mode selection happens before planning. Plan mode is the default. Ask mode runs `InterviewRunner`, which fills placeholders in a `Spec` and loops until `Spec.verify` passes; an attached spec sheet is parsed by `parse_spec_sheet` instead. Execute mode runs straight through.

Before planning, the runner recalls context through `planning._memory_context` into `Memory`, which searches hybrid dense and sparse indexes over SQLite+FAISS or Qdrant, and gathers sourced facts via `Researcher.research`. If a similar saved workflow is recalled, `adapt.adapt_experience` and `DAG.adapt_dag` instantiate it; otherwise `planning._plan` builds a new DAG of steps with deliverables and acceptance criteria. `_research_and_replan` can loop back into planning within `MAX_REPLANS`.

Execution goes through `PlanRunMixin._execute_plan` into `DAGExecutor`, which runs nodes in topological order, optionally in parallel, and checkpoints each node so a crashed run can resume. Tools are dispatched through `ToolRegistry.call` into `Sandbox.run`; plugin tools pass `preflight_plugin` and `adoption_gate` before `commit_plugin` makes them usable.

Verification is code-based: `verify_plan` checks deliverables against criteria. Failed steps are repaired up to `MAX_ATTEMPTS`, or the plan is repaired. Only then does `ApprovalGate.ask` present one decision card, failing closed on timeout. Approved work runs live and is verified with rollback on failure. Finally, `run_finalization` persists the DAG via `DagStore.learn`, records the episode in memory, updates skill lifecycle state, and records usage against the Governor, so the next similar goal recalls and adapts instead of replanning.