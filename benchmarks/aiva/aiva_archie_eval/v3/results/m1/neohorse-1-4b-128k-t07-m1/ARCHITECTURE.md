# Architecture

## Diagram

```mermaid
flowchart TD
    subgraph Entry["Entry & Configuration"]
        A[main.py] --> B[GoalRunner]
        B --> C{Mode Selection}
        C -->|Default| D[Plan Mode]
        C -->|User Chooses| E[Ask Mode]
        C -->|User Chooses| F[Execute Mode]
    end

    subgraph Spec["Specification"]
        E --> G[InterviewRunner]
        G --> H[Spec]
        F --> H
        D --> H
    end

    subgraph Research["Research & Knowledge"]
        H --> I[Researcher]
        I --> J[Web Search / YouTube]
        I --> K[Memory Recall]
        J --> L[ResearchReport]
        K --> L
    end

    subgraph Planning["Planning"]
        L --> M[PlanningMixin]
        M --> N[DAG]
        N --> O{DAG Valid?}
        O -->|No| M
        O -->|Yes| P[DAGExecutor]
    end

    subgraph Execution["Execution"]
        P --> Q[PlanRunMixin]
        Q --> R[verify_plan]
        R --> S{Pass?}
        S -->|Fail| T[Repair ≤ 3 Attempts]
        T --> Q
        S -->|Pass| U[ApprovalGate]
    end

    subgraph Approval["Human Loop"]
        U --> V{Human Decision}
        V -->|Approve| W[Sandbox]
        V -->|Reject| X[Abort]
    end

    subgraph SandboxRuntime["Sandbox Runtime"]
        W --> Y[ToolRegistry]
        W --> Z[PluginRegistry]
        Y --> AA[Sandbox]
        Z --> AA
    end

    subgraph Learn["Learning"]
        AA --> AB[adapt_experience]
        AA --> AC[run_learn_cycle]
        AB --> AD[DagStore]
        AC --> AE[skill_library]
        AB --> AF[verify_plan]
    end

    X --> AG[Failure Lessons]
    AG --> AE
    AE --> AH[Memory]
    AD --> AH
    AF --> AH

    style A fill:#f8f8f8,stroke:#333,stroke-width:2px
    style B fill:#f8f8f8,stroke:#333,stroke-width:2px
    style C fill:#ffeb3b,stroke:#333,stroke-width:2px
    style E fill:#ffeb3b,stroke:#333,stroke-width:2px
    style F fill:#ffeb3b,stroke:#333,stroke-width:2px
    style G fill:#fff3e0,stroke:#333,stroke-width:2px
    style H fill:#fff3e0,stroke:#333,stroke-width:2px
    style I fill:#e8f5e9,stroke:#333,stroke-width:2px
    style M fill:#e8f5e9,stroke:#333,stroke-width:2px
    style N fill:#e8f5e9,stroke:#333,stroke-width:2px
    style O fill:#ff9800,stroke:#333,stroke-width:2px
    style P fill:#e8f5e9,stroke:#333,stroke-width:2px
    style Q fill:#e8f5e9,stroke:#333,stroke-width:2px
    style R fill:#e8f5e9,stroke:#333,stroke-width:2px
    style S fill:#ff9800,stroke:#333,stroke-width:2px
    style T fill:#ff9800,stroke:#333,stroke-width:2px
    style U fill:#fff3e0,stroke:#333,stroke-width:2px
    style V fill:#ff9800,stroke:#333,stroke-width:2px
    style W fill:#c8e6c9,stroke:#333,stroke-width:2px
    style Y fill:#c8e6c9,stroke:#333,stroke-width:2px
    style Z fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AA fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AB fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AC fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AD fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AE fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AF fill:#c8e6c9,stroke:#333,stroke-width:2px
    style AG fill:#ffcdd2,stroke:#333,stroke-width:2px
```

## How it works

Aidon executes user goals through a single orchestrator, `GoalRunner` in `src/agentic/loop.py`, which is instantiated and invoked from the entry point `src/system/main.py`. The runner first selects a mode: Plan (default), Ask, or Execute. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` conducts a guided chat to produce a verified `Spec` object defined in `src/agentic/spec.py`; Execute mode and Plan mode both accept the spec directly from the user.

Once the spec is ready, `Researcher` in `src/agentic/research.py` gathers facts via web search and YouTube, cross-referenced against `Memory` in `src/memory/memory.py` for hybrid recall. The spec and research context feed `PlanningMixin._plan()` in `src/agentic/planning.py`, which constructs a DAG (directed acyclic graph) of steps with dependencies, deliverables, and acceptance criteria. The DAG is validated in `src/agentic/dag.py`; if invalid, planning retries.

`DAGExecutor` in `src/agentic/dag_executor.py` then executes the DAG, using `PlanRunMixin._execute_plan()` in `src/agentic/plan_run.py` as the coordinator. Each step runs inside `Sandbox` (`src/capabilities/sandbox.py`), invoked through `ToolRegistry` (`src/capabilities/tools.py`) for sandbox tools and `PluginRegistry` (`src/capabilities/plugins.py`) for adopted skills/plugins. After execution, `verify_plan()` in `src/agentic/verify.py` checks deliverables against the plan's criteria.

If verification fails, the plan repairs itself (at most three attempts) and retries. Only after passing verification does `ApprovalGate` (`src/interface/approval.py`) present a decision card to the human; the gate fails closed on timeout. Approved actions proceed to live execution in the sandbox.

Upon successful completion, `adapt_experience()` in `src/agentic/adapt.py` adapts the DAG to similar goals, and `run_learn_cycle()` in `src/agentic/learn_cycle.py` persists new skills to the skill library. Both pathways write to `Memory` and `DagStore` (`src/agentic/dag_store.py`), enabling the next similar goal to reuse and adapt past workflows. The `Governor` in `src/agentic/governor.py` caps calls, tokens, and learns per conversation, while `SkillLifecycleStore` in `src/capabilities/skill_lifecycle.py` tracks skill success/failure states.