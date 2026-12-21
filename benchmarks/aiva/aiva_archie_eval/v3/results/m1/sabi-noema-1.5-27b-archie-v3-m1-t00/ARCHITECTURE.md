# Architecture

## Diagram

```mermaid
flowchart TD
    A["User Goal (chat / WhatsApp / Slack / CLI)"] --> B["main.py — parse & dispatch"]
    B --> C["runtime.py — build Sandbox, Memory, ApprovalGate, Governor"]
    C --> D["loop.py — GoalRunner.run()"]
    D --> E{"Mode?"}
    E -->|Ask| F["interview.py — InterviewRunner guided Q&A"]
    F --> G["spec.py — Spec.verify()"]
    G --> H
    E -->|Plan / Execute| H["research.py — Researcher.research()"]
    H --> I["planning.py — PlanningMixin._plan() builds DAG"]
    I --> J{"dag_store.py — similar saved DAG?"}
    J -->|Yes| K["adapt.py — adapt_experience() modifies saved DAG"]
    K --> L
    J -->|No| L["dag.py — DAG.validate() + topological_order()"]
    L --> M["plan_run.py — PlanRunMixin._execute_plan()"]
    M --> N["dag_executor.py — DAGExecutor.execute()"]
    N --> O["sandbox.py — Sandbox.run() + tools.py — ToolRegistry.call()"]
    O --> P["verify.py — verify_plan()"]
    P --> Q{"All criteria pass?"}
    Q -->|"No (attempts < 3)"| R["Repair failed steps"]
    R --> N
    Q -->|Yes| S["approval.py — ApprovalGate.ask()"]
    S --> T{"Approved?"}
    T -->|"No / timeout"| U["Fail closed — no live action"]
    T -->|Yes| V["Live execution — approved steps only"]
    V --> W["verify.py — post-live verification"]
    W --> X{"Live OK?"}
    X -->|No| Y["Rollback"]
    X -->|Yes| Z["dag_store.py — DagStore.learn() + memory.py — Memory.record_episodic()"]
    Z --> AA["learn_cycle.py — run_learn_cycle() idle consolidation"]
```

## How it works

Aidon's goal-execution architecture is a linear pipeline with two bounded feedback loops, designed so that no unverified or unapproved action ever reaches the user's environment.

**Entry and environment assembly.** The user's goal arrives through any surface (WebUI, WhatsApp, Slack, or CLI) and is parsed by `main.py`. That module delegates to `runtime.py`, which constructs the full execution context in one place: an isolated `Sandbox` (Bubblewrap, Docker, Modal, or SSH), a hybrid `Memory` instance backed by SQLite+FAISS or Qdrant with EmbeddingGemma vectors, a fail-closed `ApprovalGate` with a configurable timeout, and a `Governor` that caps calls, tokens, and learn operations per conversation. A `ModelClient` (Muse Spark Open via Baseten, or a local Ollama/Llama 3.2 endpoint for lightweight turns) is wired in as the reasoning engine for every phase that needs generation.

**Mode selection and specification.** `GoalRunner.run()` in `loop.py` is the single orchestration point. It composes seven mixins—`PlanningMixin`, `PlanRunMixin`, `PlanExecutionMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `CapabilityInterviewMixin`—so that one class drives the entire lifecycle. If the user chose Ask mode, `InterviewRunner` (`interview.py`) conducts a guided conversation to fill in missing details, then `Spec.verify()` in `spec.py` confirms the specification is complete and internally consistent before planning begins. In Plan or Execute mode the flow skips the interview and proceeds directly.

**Research and planning.** `Researcher` (`research.py`) performs real web fetches with source attribution, producing a `ResearchReport` of facts tied to URLs. `PlanningMixin._plan()` (`planning.py`) then asks the model to construct a plan as a `DAG` (`dag.py`)—nodes with deliverables, acceptance criteria, and dependency edges—rather than a flat list. Before committing to a fresh plan, the system checks `DagStore` (`dag_store.py`) for a previously saved DAG that is similar enough (via `dag_similarity_threshold`). If one exists, `adapt_experience()` (`adapt.py`) generalises the old nodes, maps distinctive words to the new goal, and produces an adapted DAG, saving the cost of re-planning. Otherwise the new DAG is validated (`DAG.validate()`) and ordered (`topological_order()`).

**Sandboxed execution and verification.** `PlanRunMixin._execute_plan()` (`plan_run.py`) coordinates the run. It hands the ordered DAG to `DAGExecutor` (`dag_executor.py`), which walks the topological levels, executes each node inside the `Sandbox` (`sandbox.py`) through the `ToolRegistry` (`tools.py`), and writes crash-resume checkpoints so a interrupted run can pick up where it left off. After every node (or batch) completes, `verify_plan()` (`verify.py`) checks the actual deliverables on disk against the acceptance criteria—reading files, extracting text from PDFs and office documents, checking currency totals, and confirming requested content is present. This is evidence-based verification, not a model assertion.

**Repair loop.** If any criterion fails and the attempt count is below `MAX_ATTEMPTS` (3), the failed steps are repaired and the `DAGExecutor` re-runs only those nodes. This is the first bounded cycle in the flow: execute → verify → repair → re-execute, at most three times.

**Human approval gate.** Once all criteria pass in the sandbox, `ApprovalGate.ask()` (`approval.py`) presents a single decision card to the user. The gate is fail-closed: if the user does not respond within the timeout, or explicitly rejects, no live action is taken. Approval can also be given by replying "approve" on WhatsApp or Slack.

**Live execution and rollback.** Only the steps that were explicitly approved are executed outside the sandbox. A second `verify_plan()` call confirms the live results. If live verification fails, the system rolls back the changes.

**Learning and consolidation.** On success, `DagStore.learn()` persists the DAG so future similar goals can recall and adapt it, and `Memory.record_episodic()` stores the conversation and outcome in the vector store for hybrid recall. During idle periods, `run_learn_cycle()` (`learn_cycle.py`) consolidates the skill library, retiring low-value skills and promoting proven ones, keeping the capability set lean.

The `Governor` (`governor.py`) runs as a cross-cutting guard: every model call, token spend, and learn operation is checked against per-conversation caps, and the check fails closed if the budget is exceeded. The `Governor` and `ApprovalGate` together ensure that the agent's autonomy is always bounded by both resource limits and explicit human consent.