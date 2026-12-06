# Architecture

Aidon turns one plain-language goal into a verified result by moving a single run through a fixed order of phases. The entry point is `src/system/main.py`, which loads `Config` from `src/system/config.py`, wires the run with the helpers in `src/system/runtime.py` (governor, memory, approval gate, sandbox/workspace), and hands the goal to `GoalRunner.run` in `src/agentic/loop.py`.

## Diagram

```mermaid
flowchart TD
    U["User goal from chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py: main"]
    MAIN --> CFG["src/system/config.py: Config.load"]
    CFG --> RT["src/system/runtime.py: _make_governor, _make_memory, _cli_gate, _run_sandbox, _run_workspace"]
    RT --> GR["src/agentic/loop.py: GoalRunner.run with goal, spec, research_report, live_actions"]

    GR --> GOV{"src/agentic/governor.py: Governor.check within caps"}
    GOV -->|"over budget, fails closed"| DONE["src/agentic/run_types.py: RunReport plus loop.format_run_stats"]
    GOV -->|"within budget"| MODE{"Run mode"}

    MODE -->|"Ask"| INT["src/agentic/interview.py: InterviewRunner"]
    INT --> SPEC["src/agentic/spec.py: Spec.verify"]
    MODE -->|"attached spec sheet"| PARSE["src/agentic/spec.py: parse_spec_sheet"]
    PARSE --> SPEC
    MODE -->|"Plan default or Execute"| MEM

    SPEC --> MEM["src/memory/memory.py: Memory.recall_both and conversation_context"]
    MEM --> STORE["src/memory/stores.py: SQLiteFaissStore, QdrantStore, or SQLiteStore"]
    STORE --> RES
    MEM --> RES["src/agentic/research.py: Researcher.research producing a ResearchReport"]

    RES --> NEED{"A capability is missing"}
    NEED -->|"yes"| PLUG["src/capabilities/plugins.py: PluginRegistry.adopt with preflight_plugin, scan_plugin, ask_plugin_approval, commit_plugin"]
    PLUG --> PLAN
    NEED -->|"no"| PLAN["src/agentic/planning.py: PlanningMixin._plan through ModelClient"]

    PLAN --> SIM{"A past workflow is similar enough"}
    SIM -->|"yes"| ADAPT["src/agentic/adapt.py: adapt_experience and src/agentic/dag.py: adapt_dag"]
    ADAPT --> DAGV["src/agentic/dag.py: DAG.validate producing plan steps"]
    DAGV --> PLANTYPES
    SIM -->|"no"| PLANTYPES["src/agentic/run_types.py: Plan of Steps with deliverables and criteria"]

    PLANTYPES --> PEX["src/agentic/plan_run.py: PlanRunMixin._execute_plan or src/agentic/dag_executor.py: DAGExecutor"]
    PEX --> SB["src/capabilities/sandbox.py: Sandbox.run through src/capabilities/tools.py: ToolRegistry.call"]
    SB --> VERIFY{"src/agentic/verify.py: verify_plan criteria met by code"}

    VERIFY -->|"yes"| GATE
    VERIFY -->|"no"| RETRY{"Failed steps and MAX_ATTEMPTS or MAX_PLAN_REPAIRS still allow a retry"}
    RETRY -->|"yes"| FIX["Repair only the failed steps"]
    FIX --> SB
    RETRY -->|"no"| REPLAN{"Replan budget MAX_REPLANS remaining"}
    REPLAN -->|"yes"| RRP["src/agentic/planning.py: PlanningMixin._research_and_replan"]
    RRP --> PLAN
    REPLAN -->|"no"| DONE

    GATE["src/interface/approval.py: ApprovalGate.ask before any live action"] --> DEC{"Human Decision"}
    DEC -->|"approve"| LIVE["Live execution of the approved actions only, in the backend chosen by runtime"]
    DEC -->|"reject or timeout, fail closed"| DONE
    LIVE --> LIVEOK{"Verification of the live deliverables"}
    LIVEOK -->|"pass"| FINAL
    LIVEOK -->|"fail"| DONE
    FINAL["Governor.record and src/agentic/run_finalization.py"] --> DONE

    DONE --> LEARN["src/agentic/dag_store.py: DagStore.learn and src/memory/memory.py: Memory.record_episodic"]
    LEARN --> LIFE["src/capabilities/skill_lifecycle.py: LifecycleStore"]
    LIFE -.->|"recalled and adapted on the next similar goal"| MEM
```

## How it works

The flow is a single pass over a fixed schedule, guarded at both ends by caps and by a human. `Config.load` reads the environment and `.env`, and `runtime.py` builds the run's collaborators before `GoalRunner` starts: a `Governor` for per-conversation call, token, and learn limits that fails closed, a `_LazyMemory` wrapping the memory framework, an `ApprovalGate` for interactive runs, and the sandbatory (a `Sandbox` plus a run workspace) that decides where steps will actually execute.

The mode decision happens early. Ask mode runs `InterviewRunner`, which asks questions in conversation and produces a `Spec` that must survive `Spec.verify`; an attached spec sheet reaches the same checkpoint through `parse_spec_sheet`. Recall then goes to `Memory.recall_both`, backed by `stores.py`, which decides between FAISS-accelerated SQLite, Qdrant, or plain SQLite. Research through `Researcher` yields a `ResearchReport` of sourced facts rather than model assertions, and if the run needs a capability it does not have, the plugin path in `capabilities/plugins.py` runs: preflight, a blocking scan, and an explicit approval before the tool is committed.

Planning is where reuse shows up. `PlanningMixin._plan` calls the model through `ModelClient`; when a similar past workflow exists, `adapt_experience` and `DAG.adapt_dag` transform it, `DAG.validate` checks it, and its nodes become ordinary plan steps in `run_types.Plan`. Execution happens sandbox-first via `Sandbox.run` and `ToolRegistry.call`, and verification is by code: `verify_plan` checks deliverables and acceptance criteria and requires positive evidence, not assertions. Failures repair only the failed steps within `MAX_ATTEMPTS`, and exhausted runs may replan within `MAX_REPLANS`, which sends the flow back through planning.

Only after sandbox steps verify does `ApprovalGate.ask` present the decision card; rejection or timeout stops the run without touching anything live. Approved actions run in the live backend, are re-verified, and then `run_finalization` writes the report together with `format_run_stats`. Finally, the successful shape of the run is learned: `DagStore.learn` persists the DAG and `Memory.record_episodic` stores the episode, so the next similar goal recalls and adapts it at the recall-and-adapt step instead of planning from scratch.