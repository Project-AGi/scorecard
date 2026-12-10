# Architecture

# Architecture

Aidon runs one goal from plain language to a verified, approved result. The flow below is drawn only from the pinned snapshot (`src/` layout plus the signatures of the flow-critical files) and the run order described in the README.

## Diagram

```mermaid
flowchart TD
    USER["User goal in natural language via CLI, chat, WhatsApp, or Slack"]
    USER --> MAIN["src/system/main.py main(argv)"]
    MAIN --> CONF["src/system/config.py Config.load(home)"]
    MAIN --> RT["src/system/runtime.py _make_memory, _make_governor, _run_sandbox, _cli_gate, _make_web_researcher"]
    RT --> MEMO["src/memory/memory.py Memory and src/memory/stores.py make_store"]
    RT --> GOVO["src/agentic/governor.py Governor.check"]
    RT --> SBX["src/capabilities/sandbox.py Sandbox.isolated"]
    RT --> GR["src/agentic/loop.py GoalRunner.run(goal, spec, research_report, live_actions)"]
    MEMO --> GR
    MC["src/system/model_client.py HttpModelClient.chat_response"]
    MC --> GR
    GR --> GOV["src/agentic/governor.py Governor.check(conversation_id)"]
    GOV --> MODE{"Mode selection: Plan, Ask, or Execute"}
    MODE -->|Ask| IV["src/agentic/interview.py InterviewRunner.start_from_message"]
    MODE -->|attached spec sheet| LSP["src/agentic/interview.py InterviewRunner.load_attached_spec"]
    MODE -->|Plan default| PLN["src/agentic/planning.py PlanningMixin._plan"]
    MODE -->|Execute| EXE["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    IV --> SPV["src/agentic/spec.py Spec.verify"]
    LSP --> SPV
    SPV --> SPOK{"Spec verified?"}
    SPOK -->|no, ask again| IV
    SPOK -->|yes| PLN
    PLN --> MEMR["src/memory/memory.py Memory.recall_both and conversation_context"]
    MEMR --> RECD{"Past workflow recalled?"}
    RECD -->|no| RRP["src/agentic/planning.py PlanningMixin._research_and_replan"]
    RECD -->|yes| ADP["src/agentic/adapt.py adapt_experience and src/agentic/dag.py adapt_dag"]
    ADP --> RRP
    RRP --> RESR["src/agentic/research.py Researcher.research"]
    RESR --> RREP["src/agentic/research.py ResearchReport"]
    RREP --> PLN
    PLN --> DAGB["src/agentic/dag.py DAG.validate and DAG.topological_order"]
    DAGB --> DAGOK{"DAG valid?"}
    DAGOK -->|no, replan| PLN
    DAGOK -->|yes| EXE
    EXE --> DAGE["src/agentic/dag_executor.py DAGExecutor.execute or execute_parallel"]
    DAGE --> TOOLC["src/capabilities/tools.py ToolRegistry.call"]
    TOOLC --> SBXR["src/capabilities/sandbox.py Sandbox.run"]
    SBXR --> GAP{"Capability gap?"}
    GAP -->|yes| PG["src/capabilities/plugin_generation.py PluginRegistry.adopt"]
    PG --> PSC["src/capabilities/plugin_scan.py scan_plugin"]
    PSC --> PPT["src/capabilities/sandbox.py Sandbox.run test in sandbox"]
    PPT --> PFA["src/capabilities/plugins.py preflight_plugin"]
    PFA --> PAG{"Plugin approved?"}
    PAG -->|no| PLN
    PAG -->|yes| PCA["src/capabilities/plugins.py commit_plugin"]
    PCA --> PSL["src/capabilities/skill_lifecycle.py LifecycleStore.record_success"]
    PSL --> TOOLC
    GAP -->|no| VFP["src/agentic/verify.py verify_plan"]
    SBXR --> VFP
    VFP --> VOK{"Deliverables verified?"}
    VOK -->|no, repair failed steps only| PLN
    VOK -->|yes| LIVE{"Live action required?"}
    LIVE -->|no| FIN["src/agentic/run_types.py RunReport"]
    LIVE -->|yes| APG["src/interface/approval.py ApprovalGate.ask(kind, title, body)"]
    APG --> ADEC{"Decision: approve, reject, or timeout"}
    ADEC -->|reject| FIN
    ADEC -->|timeout, fail closed| FIN
    ADEC -->|approve| LVA["Live execution of approved actions only"]
    LVA --> LVOK{"Live step ok?"}
    LVOK -->|no and plan_is_reversible| RBL["Rollback via src/agentic/run_types.py plan_is_reversible"]
    RBL --> FIN
    LVOK -->|yes| FIN
    FIN --> LNS["src/agentic/dag_store.py DagStore.learn(goal, nodes)"]
    FIN --> MEMW["src/memory/memory.py Memory.record_episodic and promote_to_ltm"]
    LNS --> RECD
    MEMW --> MEMR
    FIN --> LCN["src/agentic/learn_cycle.py run_learn_cycle"]
    LCN --> SLG["src/capabilities/skill_lifecycle.py LifecycleStore.governor_check"]
    SLG --> PLN
```

## How it works

Aidon's goal execution is a single, bounded loop with several human and code checkpoints, not an open-ended agent conversation. `main()` in `src/system/main.py` parses the goal, loads `Config` from the environment and `.env`, and uses `src/system/runtime.py` to build the collaborators the runner needs: a lazily constructed `Memory` (`_make_memory`, `_LazyMemory`), a file-based `Governor` (`_make_governor`), a `Sandbox` (`_run_sandbox`, `_run_workspace`), an approval gate (`_cli_gate`), and a web researcher (`_make_web_researcher`). The model is reached through one interface, `ModelClient` and its `HttpModelClient` implementation, so the reasoning tier is swappable.

Everything then enters `GoalRunner.run(goal, spec, research_report, live_actions)` in `src/agentic/loop.py`. The runner composes mixins rather than monolithic logic: `PlanningMixin` builds plans, `PlanRunMixin` coordinates validation, repair and execution, `ToolDispatchMixin` dispatches tools, `CapabilityInterviewMixin` handles the interview path, and `RunFinalizationMixin` closes the run. Mode selection happens first: Ask mode drives `InterviewRunner` until `Spec.verify()` passes, an attached spec sheet is parsed straight into a `Spec`, and Plan or Execute mode skips the interview.

Planning is召回-backed and evidence-based. `Memory.recall_both` and `conversation_context` supply prior episodes; when a similar workflow is recalled, `adapt_experience` and `DAG.adapt_dag` rewrite it for the new goal instead of replaying it. `PlanningMixin._research_and_replan` calls `Researcher.research`, and only facts backed by a source excerpt enter the plan. The result is a `DAG`, validated and topologically ordered before anything runs; an invalid DAG loops back to planning within `MAX_REPLANS`.

Execution runs through `DAGExecutor`, which checkpoints each node so a crashed run can be resumed, dispatching through `ToolRegistry.call` into `Sandbox.run`. Missing capability is handled out-of-band: a generated plugin is scanned, tested in the sandbox, preflighted, and adopted only on human approval before its tools become callable. Verification is code, not assertion: `verify_plan` reads deliverables and checks criteria, and only failed steps are repaired, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

Live action is gated by `ApprovalGate.ask`, which fails closed on timeout; approved actions execute alone, and failure rolls back when `plan_is_reversible`. `RunReport` closes the run, and learning writes the DAG back through `DagStore.learn` and episodic memory, so the next similar goal reuses and adapts it. `learn_cycle` and `LifecycleStore` consolidate and cap skill growth offline.