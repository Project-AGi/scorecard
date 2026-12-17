# Architecture

Aidon is an autonomous AI agent built around a **goal‑execution loop** that turns a plain natural‑language goal into a verified, step‑by‑step plan, runs it in an isolated sandbox, obtains human approval, and then executes the approved actions. The system is organized into a few core layers: a **CLI/entry point** that loads configuration, an **agentic loop** (`src/agentic/loop.py`) that drives the entire lifecycle, and a set of **capabilities** (sandbox, tools, plugins, memory, research, interview, planning, DAG construction, verification, approval, and learning) that each implement one phase. Models (Muse Spark, Voice Transcribe, Image, etc.) are invoked through the model client layer, but the workflow itself is agentic and tool‑agnostic.

The flow starts when a user provides a goal via the command line, WebUI, chat, or Slack. The `main.py` entry point loads the configuration (`config.py`) and then asks whether the user wants **Plan** mode (default) or **Ask** mode for an interview that produces a verified spec. If *Ask* is chosen, the `interview.py` module runs a conversation to collect answers and build a spec sheet (`spec.py`). Regardless of mode, the agent proceeds to **research** (`research.py`) to gather facts, search the web and YouTube, and recall prior episodes from memory stores (`memory/`). After gathering information it constructs a **DAG** of tasks (`dag.py`, `dag_executor.py`) that defines dependencies, deliverables, and acceptance criteria. The DAG is then executed in a **sandbox** (`sandbox.py`, `tools.py`) – a confined environment (Modal, Docker, subprocess, or VM) where the command is run with resource limits and isolation. Before any live action, a human **approval gate** (`approval.py`) presents a decision card; the agent must obtain explicit approval or a timeout can cause a fail‑closed result. Once approved, the plan is run (`plan_run.py`, `run_support.py`), verified against budget, criteria, and content checks (`verify.py`), and executed. If the execution succeeds, the system logs the result, updates memory and skill lifecycle (`learn_cycle.py`, `memory/`), and stores the DAG for future reuse (`dag_store.py`). Finally, any failed steps are repaired (up to three attempts) and the loop continues for the next goal, allowing the agent to learn from past runs and adapt new workflows.

## Diagram

```mermaid
flowchart TD
    %% Start
    A[User Goal] --> B[src/system/main.py]
    B --> C[src/system/config.py]
    C --> D{{Choose Mode?}}
    D -- Plan --> E[src/agentic/planning.py]
    D -- Ask --> F[src/agentic/interview.py]
    E --> G[src/agentic/research.py]
    F --> G
    G --> H[src/agentic/dag.py]
    H --> I[src/capabilities/sandbox.py]
    I --> J[src/interface/approval.py]
    J --> K[src/agentic/plan_run.py]
    K --> L[src/agentic/verify.py]
    L --> M[Sandbox (src/capabilities/sandbox.py)]
    M --> N[Live execution]
    N --> O[Learn & Memory (src/agentic/learn_cycle.py, src/memory/)]
    O --> P[DAG Store (src/agentic/dag_store.py)]
    style A fill:#f9f9f9
    style D fill:#ffebcc,stroke:#fcc
    %% Cycle back to start (optional)
    subgraph "Loop"
        D -->|yes| A
    end
```

## How it works

Aidon’s goal‑execution pipeline can be broken into seven high‑level stages:

1. **Entry & Configuration** – The CLI (`main.py`) starts the process and loads `config.py` to set up paths, models, and credentials.  
2. **Mode Selection** – A decision node asks whether the user prefers **Plan mode** (default) or **Ask mode** for a guided interview. The interview module (`interview.py`) gathers answers and builds a **Spec** (`spec.py`).  
3. **Research & Recall** – The research module (`research.py`) fetches facts from the web, YouTube, and internal knowledge bases. The memory system (`memory/`) stores and retrieves text, embeddings, and episodes for hybrid recall.  
4. **Planning** – A planning mixin (`planning.py`) creates a **DAG** (`dag.py`) that expresses tasks, dependencies, deliverables, and acceptance criteria. The DAG is adaptable and can be re‑trained via `adapt.py`.  
5. **Sandbox Execution** – The capabilities layer runs the chosen commands in a **sandbox** (`sandbox.py`, `tools.py`). The sandbox isolates the environment, applies resource limits, and executes via subprocess, Docker, or Modal.  
6. **Approval Gate** – Before any live action, an `ApprovalGate` (`approval.py`) presents a decision card. The agent must receive explicit *approve* or *reject*; the gate fails closed if no response arrives within the timeout.  
7. **Live Run & Verification** – Once approved, `plan_run.py` (and related support) orchestrates execution, verifies the plan with `verify.py` (budget, content, criteria), and handles rollback on failure.  
8. **Learning & Persistence** – After successful runs, the system logs the DAG, updates skills via `learn_cycle.py`, writes memory entries, and stores the DAG in `dag_store.py` for future reuse. This creates a feedback loop that lets the agent adapt to new goals, reducing tokens and calls over time.

The architecture is deliberately modular: each capability is a separate class/module, and connections follow the natural data flow (goals → config → mode → research → planning → sandbox → approval → execution → learning). Decision diamonds represent branching choices (mode, research completeness, approval, etc.), and cycles are indicated where the loop returns to earlier phases (e.g., after learning the agent can adapt its DAG). All components live on the host machine or in remote sandboxes, with no central Aidon‑hosted service; keys and data remain local unless explicitly sent to external APIs (Fish Audio, Gmail, Slack, etc.). This design enables rapid prototyping, safe execution, and continuous improvement through persistent memory and skill lifecycle management.