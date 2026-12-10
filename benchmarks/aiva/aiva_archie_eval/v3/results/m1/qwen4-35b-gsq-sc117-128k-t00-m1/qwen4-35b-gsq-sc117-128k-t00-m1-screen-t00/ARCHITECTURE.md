# Architecture

Aidon executes a single user goal end to end: it turns plain language into a verified specification, recalls prior episodes and knowledge, researches with sources, builds a DAG plan, runs it in a sandbox, verifies the deliverables by code, asks a human to approve any live action, and then persists what it learned so the next similar goal can be adapted instead of re-planned.

## Diagram

```mermaid
flowchart TD
    U["User goal in plain language: chat, WhatsApp, Slack, or CLI"] --> M["src/system/main.py: main(argv)"]
    M --> CLI["src/system/cli_webui.py: run_webui"]
    CLI --> W["src/interface/webui.py: WebUI surface"]
    M --> CFG["src/system/config.py: Config.load"]
    M --> RT["src/system/runtime.py: _make_memory, _make_governor, _cli_gate, _run_sandbox, _run_workspace, _make_web_researcher"]
    RT --> CFG
    RT --> MC["src/system/model_client.py: ModelClient, HttpModelClient, MetaModelAPIClient"]
    RT --> MEM["src/memory/memory.py: Memory"]
    RT --> SB["src/capabilities/sandbox.py: Sandbox"]
    RT --> GOV["src/agentic/governor.py: Governor"]
    M --> GR["src/agentic/loop.py: GoalRunner"]
    GR --> GOV
    GR --> MODE{"Mode selection"}
    MODE -- "Ask mode" --> IV["src/agentic/interview.py: InterviewRunner.start_from_message"]
    MODE -- "attached spec sheet" --> SP["src/agentic/interview.py: InterviewRunner.load_attached_spec"]
    MODE -- "Plan mode (default) or Execute mode" --> RUN["src/agentic/loop.py: GoalRunner.run(goal, spec, research_report, live_actions)"]
    IV --> SPEC["src/agentic/spec.py: Spec.verify"]
    SP --> SPEC
    SPEC --> RUN
    RUN --> RECALL["src/memory/memory.py: Memory.recall_both, conversation_context"]
    RECALL --> STORE["src/memory/stores.py: make_store, SQLite+FAISS, Qdrant, SQLite"]
    RUN --> RES["src/agentic/research.py: Researcher.research"]
    RES --> RR["src/agentic/research.py: ResearchReport"]
    RR --> PLAN["src/agentic/planning.py: PlanningMixin._plan"]
    RUN --> PLAN
    PLAN --> SIM{"Similar saved workflow recalled?"}
    SIM -- "yes" --> ADAPT["src/agentic/adapt.py: adapt_experience"]
    ADAPT --> DAGA["src/agentic/dag.py: DAG.adapt_dag"]
    SIM -- "no" --> DAGN["src/agentic/dag.py: DAG and DAGNode"]
    DAGA --> REPLAN["src/agentic/planning.py: PlanningMixin._research_and_replan"]
    DAGN --> REPLAN
    REPLAN --> RQ{"Replan needed"}
    RQ -- "yes" --> PLAN
    RQ -- "no" --> EXEC["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    EXEC --> DAGE["src/agentic/dag_executor.py: DAGExecutor.execute"]
    DAGE --> TD["src/agentic/tool_dispatch.py: ToolDispatchMixin"]
    TD --> TOOLS["src/capabilities/tools.py: ToolRegistry.call"]
    TOOLS --> SANDBOX["src/capabilities/sandbox.py: Sandbox.run"]
    SANDBOX --> OK{"SandboxResult.ok()"}
    OK -- "no" --> REPAIR["Repair failed step only, up to MAX_ATTEMPTS"]
    REPAIR --> EXEC
    OK -- "yes" --> VERIFY["src/agentic/verify.py: verify_plan"]
    VERIFY --> VP{"Acceptance criteria met"}
    VP -- "no" --> REPAIR
    VP -- "yes" --> APPROVE["src/interface/approval.py: ApprovalGate.ask"]
    APPROVE --> DEC{"Decision"}
    DEC -- "reject or timeout, fail closed" --> STOP["Run ends with no live action"]
    DEC -- "approve" --> LIVE["Live execution of approved actions only"]
    LIVE --> LV{"Live verification passes"}
    LV -- "no" --> ROLL["Rollback"]
    ROLL --> STOP
    LV -- "yes" --> FIN["src/agentic/run_finalization.py: RunFinalizationMixin"]
    FIN --> DS["src/agentic/dag_store.py: DagStore.learn"]
    FIN --> PLG["src/capabilities/plugins.py: PluginRegistry.adopt"]
    PLG --> PRE["src/capabilities/plugins.py: preflight_plugin, scan_plugin, ask_plugin_approval"]
    PRE --> PG{"Human approves plugin"}
    PG -- "yes" --> COMMIT["src/capabilities/plugins.py: commit_plugin"]
    PG -- "no" --> DROP["Plugin not adopted"]
    COMMIT --> SKILL["src/capabilities/skill_lifecycle.py: LifecycleStore.record_success"]
    DS --> MEMREC["src/memory/memory.py: Memory.record_episodic"]
    SKILL --> MEMREC
    MEMREC --> NEXT["Next similar goal reuses and adapts"]
    NEXT --> SIM
```

## How it works

`src/system/main.py` is the single entry point. It parses arguments with `cli_parser`, can hand off to the WebUI through `cli_webui.run_webui`, and otherwise builds the runtime and constructs a `GoalRunner` from `src/agentic/loop.py`. Before any goal runs, `src/system/runtime.py` assembles the pieces the loop needs: `Config.load` for settings, a `ModelClient` (HTTP or Meta Model API) for inference, a lazily created `Memory`, a `Governor` for per-conversation caps, an approval gate, and a `Sandbox` for isolated work.

The mode decision happens first. Ask mode routes to `InterviewRunner.start_from_message`, an attached spec sheet routes to `load_attached_spec`; both converge on `Spec.verify` so the goal becomes a checked specification before planning. Plan mode is the default and Execute mode runs straight through.

`GoalRunner.run` then recalls prior episodes and knowledge through `Memory.recall_both` and `conversation_context`, backed by whichever vector store `make_store` selects, and gathers sourced facts with `Researcher.research`, producing a `ResearchReport`. `PlanningMixin._plan` turns the goal, spec, research context, recalled skills, and failure lessons into steps, and `_research_and_replan` can loop back into planning. When a similar saved workflow exists, `adapt_experience` and `DAG.adapt_dag` instantiate it instead of re-planning; otherwise a fresh `DAG` is built.

Execution is coordinated by `PlanRunMixin._execute_plan` and `DAGExecutor.execute`. Steps are dispatched through `ToolDispatchMixin` into `ToolRegistry.call`, which is the only tool surface the loop executes directly, and finally into `Sandbox.run`. A failed step is repaired in place, at most `MAX_ATTEMPTS` times, then `verify_plan` checks deliverables against acceptance criteria by code. Only when verification passes does `ApprovalGate.ask` present the decision card, which fails closed on timeout or rejection. Approved actions run live, are verified again, and roll back on failure.

Finally, `RunFinalizationMixin` persists the outcome: `DagStore.learn` saves the workflow for future adaptation, and new tools go through `PluginRegistry.adopt`, preflight scanning, and human approval before `LifecycleStore.record_success`. The recorded episode feeds the next similar goal, closing the loop.