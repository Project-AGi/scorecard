# Architecture

## Diagram

```mermaid
flowchart TD
    U[User goal] --> CLI[src/system/main.py<br/>CLI entry]
    CLI --> RT[src/system/runtime.py<br/>runtime construction]
    RT --> GR[src/agentic/loop.py<br/>GoalRunner.run]
    GR --> MODE{Mode}
    MODE -->|Plan (default)| PLAN[src/agentic/planning.py<br/>PlanningMixin._plan]
    MODE -->|Ask| INT[src/agentic/interview.py<br/>InterviewRunner]
    INT --> SPEC[src/agentic/spec.py<br/>Spec]
    SPEC --> PLAN
    MODE -->|Execute| PLAN
    PLAN --> MEM[src/memory/memory.py<br/>Memory.recall]
    PLAN --> RES[src/agentic/research.py<br/>Researcher.research]
    MEM --> PLAN
    RES --> PLAN
    PLAN --> DAG[src/agentic/dag.py<br/>DAG]
    DAG --> EXEC[src/agentic/dag_executor.py<br/>DAGExecutor]
    EXEC --> SB[src/capabilities/sandbox.py<br/>Sandbox]
    EXEC --> TOOLS[src/capabilities/tools.py<br/>ToolRegistry]
    EXEC --> VERIFY[src/agentic/verify.py<br/>verify_plan]
    VERIFY -->|fail, ≤3 attempts| EXEC
    VERIFY -->|ok| APPROVE{src/interface/approval.py<br/>ApprovalGate}
    APPROVE -->|approve| LIVE[src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan]
    APPROVE -->|reject / timeout| STOP[Stop]
    LIVE --> MEM2[src/memory/memory.py<br/>persist]
    LIVE --> STORE[src/agentic/dag_store.py<br/>DagStore.learn]
    LIVE --> LEARN[src/agentic/learn_cycle.py<br/>run_learn_cycle]
    LEARN --> SKILL[src/capabilities/skill_lifecycle.py<br/>LifecycleStore]
    PLAN --> ADAPT[src/agentic/adapt.py<br/>adapt_experience]
    ADAPT --> PLAN
```

## How it works

Aidon is an autonomous goal-execution agent. The user gives a goal in chat, WhatsApp/Slack, or the CLI; `src/system/main.py` parses the command, `src/system/runtime.py` builds the runtime pieces (memory, sandbox, gate, governor, researcher), and `src/agentic/loop.py`'s `GoalRunner` drives the loop.

The loop is mode-driven: Plan is the default, Ask runs a guided interview (`src/agentic/interview.py` → `src/agentic/spec.py`) that produces a verified spec, and Execute runs straight through. Planning (`PlanningMixin._plan` in `src/agentic/planning.py`) combines a goal, optional spec, research context, and memory recall (`src/memory/memory.py`, backed by SQLite+FAISS or Qdrant via `src/memory/stores.py`) into a plan. Research (`src/agentic/research.py`) fetches sourced facts; plans are represented as a DAG (`src/agentic/dag.py`) with nodes, dependencies, deliverables, and criteria.

Execution runs in a sandbox (`src/capabilities/sandbox.py`) via `DAGExecutor` (`src/agentic/dag_executor.py`), which checkpoints and supports resume/parallel workers. Tools come from `src/capabilities/tools.py` (ToolRegistry) and adopted plugins (`src/capabilities/plugins.py`, `skill_lifecycle.py`). Verification is code-based (`src/agentic/verify.py`: deliverable checks, ledger, criteria), not model assertion; failed steps are repaired at most 3 attempts.

Before any live action, the `ApprovalGate` (`src/interface/approval.py`) presents a decision card and fails closed on timeout. Approved work executes via `PlanRunMixin._execute_plan` (`src/agentic/plan_run.py`), then learns: the DAG is persisted (`src/agentic/dag_store.py`), skills advance through the lifecycle, and an idle self-improvement cycle (`src/agentic/learn_cycle.py`) consolidates the skill library. Past workflows are recalled and adapted (`src/agentic/adapt.py`) to similar goals, reducing repeated planning.

Supporting pieces: `src/agentic/governor.py` caps calls/tokens/learns per conversation; `src/agentic/budgets.py` tracks budgets; model access goes through `src/system/model_client.py` (HttpModelClient, NativeModelClient, MetaModelAPIClient, FakeClient). The memory layer (`src/memory/memory.py`, `stores.py`) is SQLite+FAISS preferred with Qdrant fallback, EmbeddingGemma embeddings, and hybrid ranking with retention decay.

Note: the snapshot is a signature-level v1 view, so exact internal call order is inferred from module names, docstrings, and the README's stated pipeline, not from full bodies.