ARCHITECTURE.md

# Architecture

Aidon is a single goal-driven run: a goal enters through a surface, is optionally turned into a verified specification, and then moves through a plan → sandbox-execute → verify → approve → go-live → learn sequence inside `GoalRunner.run()`.

## Diagram

```mermaid
flowchart TD
    A["User goal via chat, WhatsApp, Slack, or CLI"] --> B["Entry components: src/system/main.py, src/interface/webui.py, src/interface/messaging.py, src/interface/slack_inbound.py, src/interface/v1.py"]
    B --> C["src/system/config.py Config.load() and Config.ensure_home()"]
    C --> D["src/system/runtime.py _make_governor, _make_memory, _make_web_researcher, _run_sandbox, _cli_gate, _scheduled_gate"]
    D --> E["src/system/model_client.py MetaModelAPIClient.client_for_config()"]
    E --> F{"Mode decision: Plan default, Ask interview, or Execute"}
    F -->|"Plan mode default"| J
    F -->|"Ask mode"| G
    F -->|"attached spec sheet"| H
    G["src/agentic/interview.py InterviewRunner.start_from_message()"] --> I
    H["src/agentic/interview.py load_attached_spec()"] --> I["src/agentic/spec.py Spec.verify() and parse_spec_sheet()"]
    I --> J["src/agentic/loop.py GoalRunner.run goal, spec, research_report, live_actions"]
    J --> K["src/memory/memory.py Memory.recall_both and src/agentic/planning.py _memory_context"]
    K --> P["src/agentic/adapt.py adapt_experience and src/agentic/dag.py adapt_dag"]
    P --> Q{"Reusable workflow found above dag_similarity_threshold"}
    Q -->|"yes adapt"| M
    Q -->|"no plan from scratch"| M["src/agentic/planning.py PlanningMixin._plan"]
    M --> L["src/agentic/research.py Researcher.research"]
    L --> N["src/agentic/planning.py PlanningMixin._research_and_replan"]
    N --> O["src/agentic/dag.py DAG.validate and validate_strict"]
    O --> QRY{"Strict validation passes"}
    QRY -->|"no MAX_REPLANS retries left"| AM["RunReport with failures from src/agentic/run_types.py"]
    QRY -->|"yes, or retries left"| MQ{"Replan needed from research findings"}
    MQ -->|"yes"| M
    MQ -->|"no"| R["src/agentic/plan_run.py PlanRunMixin._execute_plan"]
    R --> S["src/agentic/dag_executor.py DAGExecutor.execute, execute_parallel, or resume"]
    S --> T["src/capabilities/tools.py ToolRegistry.call"]
    T --> SB["src/capabilities/sandbox.py Sandbox.run"]
    SB --> V["src/agentic/verify.py verify_plan and check_criterion"]
    V --> W{"All step criteria satisfied"}
    W -->|"no"| X2{"Within MAX_ATTEMPTS from run_types.py"}
    X2 -->|"yes repair only failed steps"| RP["src/capabilities/repair.py repair step then re-run"]
    RP --> S
    X2 -->|"no"| AM
    W -->|"yes"| AP["src/interface/approval.py ApprovalGate.ask kind, title, body"]
    AP --> AD{"Decision from human: approve or reject"}
    AD -->|"reject or fail-closed timeout"| AM
    AD -->|"approve"| AE["src/capabilities/execution.py live execution of approved actions only"]
    AE --> AA2["src/agentic/verify.py verification after live run"]
    AA2 --> AB2{"Live run verified reversible with run_types.plan_is_reversible"}
    AB2 -->|"failed and reversible"| RB["Rollback the live action"]
    RB --> AD
    AB2 -->|"verified"| FI["src/agentic/run_finalization.py plus src/agentic/delivery_summary.py"]
    FI --> LN["src/agentic/dag_store.py DagStore.learn, src/memory/memory.py record_episodic, and src/capabilities/skill_lifecycle.py record_success"]
    LN --> GOVN["src/agentic/governor.py Governor.record"]
    GOVN --> DN["Run complete: src/interface/result_delivery.py and src/agentic/loop.py format_run_stats"]
```

## How it works

A goal arrives from one of Aidon's surfaces — the command line entry point in `src/system/main.py`, the WebUI, the messaging bridge, or the v1 API — and is normalized against `Config` before anything else happens. `src/system/runtime.py` is where the run's collaborators are assembled: the governor that caps calls and tokens, the lazily constructed memory object, the web researcher, the sandbox, and the approval gate. All model traffic goes through `ModelClient`, which hides whether the endpoint is HTTP or native.

The mode decision determines whether planning happens directly, whether `InterviewRunner` conducts a guided interview, or whether an attached spec sheet is parsed and verified by `Spec.verify()`. From that point the run is owned by `GoalRunner.run()`. It recalls prior episodes and knowledge, adapts a similar saved DAG when one clears the similarity threshold, otherwise builds a plan, enriches it with sourced research, and can replan on the findings. The result must pass strict DAG validation within the retry allowance.

Execution walks the DAG through `DAGExecutor`, dispatching tools and running commands through the sandbox. Verification is code-based, and only failing steps are repaired, up to the configured attempt ceiling. One approval card gates the transition to live actions, and it fails closed on timeout; live work is re-verified and rolled back if it is reversible. Finally the run is finalized and the successful workflow, episodes, and skill state are persisted for the next similar goal.