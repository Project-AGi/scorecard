# Architecture

## Diagram

```mermaid
graph TD
    A[User Input] --> B[GoalRunner]
    B --> C{Mode Selection}
    C -->|Plan| D[PlanningMixin]
    C -->|Ask| E[InterviewRunner]
    E --> F[Spec]
    D --> F
    F --> G[Researcher]
    G --> H[DAG]
    H --> I[DAGExecutor]
    I --> J[Sandbox]
    J --> K[ToolRegistry]
    K --> L[verify_plan]
    L --> M{ApprovalGate}
    M -->|Approve| N[Live Action]
    M -->|Reject| O[Rollback]
    N --> P[RunFinalization]
    P --> Q[learn_cycle]
    Q --> R[Memory]
```

## How it works

Aidon's architecture centers on the GoalRunner class, which orchestrates the entire lifecycle of a user goal. Upon initialization, the system determines the execution mode, either Plan or Ask. If the user selects Ask mode, the InterviewRunner engages in a dialogue to generate a verified Spec. Regardless of the mode, the PlanningMixin constructs a Directed Acyclic Graph (DAG) representing the workflow steps and dependencies. The DAG is then executed within a sandboxed environment managed by the Sandbox class, ensuring safety. The ToolRegistry facilitates the execution of specific tools within this isolated workspace. After execution, the verify_plan function checks the deliverables against the criteria. Before any live action is taken, the ApprovalGate requires human confirmation to prevent unverified actions. Upon completion, the RunFinalization mixin finalizes the run, and the learn_cycle module updates the Memory system with new experiences. This loop allows the agent to adapt and improve over time, persisting successful workflows for future use. The system also supports research via the Researcher class to gather facts when planning, ensuring decisions are grounded in evidence. The entire process is governed by the Config and Runtime modules to manage environment and resources.