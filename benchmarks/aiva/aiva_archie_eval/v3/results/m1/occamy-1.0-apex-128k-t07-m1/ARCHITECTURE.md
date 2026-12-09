# Architecture

## Diagram

```mermaid
flowchart TD
  A[system/main.py] --> B[agentic/loop.py::GoalRunner.run]
  B --> C{agentic/interview.py Ask mode?}
  C -->|Yes| D[agentic/interview.py::InterviewRunner]
  D --> E[agentic/spec.py::Spec.verify]
  E --> F[agentic/research.py::Researcher.research]
  C -->|No| F
  F --> G[agentic/planning.py::PlanningMixin._plan]
  G --> H[agentic/dag.py::DAG]
  H --> I[agentic/verify.py::verify_plan]
  I --> J[agentic/dag_executor.py::DAGExecutor.execute]
  J --> K[capabilities/sandbox.py::Sandbox.run]
  K --> L[capabilities/tools.py::ToolRegistry.call]
  L --> M{agentic/plan_run.py::PlanRunMixin Repair needed?}
  M -->|Yes, under 3 attempts| J
  M -->|No| N[agentic/verify.py::verify_plan]
  N --> O{interface/approval.py Approval gate}
  O -->|Rejected| P[capabilities/sandbox.py rollback]
  O -->|Approved| Q[Live execution]
  Q --> R[agentic/learn_cycle.py::run_learn_cycle]
  R --> S[agentic/dag_store.py::DagStore.save]
  S --> T[capabilities/skill_lifecycle.py]
  T --> U[agentic/run_finalization.py::RunFinalizationMixin]
  U --> V[End: goal complete]
  P --> U
```

## How it works

Aidon executes a user's goal as a controlled, verifiable pipeline rather than an open-ended chat. The entry point `system/main.py` hands the goal to `agentic/loop.py::GoalRunner.run`, which first resolves the operating mode. If the user chooses Ask mode, `agentic/interview.py::InterviewRunner` conducts a guided interview that materializes into a `agentic/spec.py::Spec`, which `verify()` checks before the run proceeds; Plan mode skips this interview and proceeds directly to research. Next, `agentic/research.py::Researcher.research` gathers sourced facts instead of relying on model assertions. The planning phase, driven by `agentic/planning.py::PlanningMixin._plan`, structures the work into a `agentic/dag.py::DAG` where each node carries a task, deliverable, dependencies, and acceptance criteria. The plan is then checked by `agentic/verify.py::verify_plan` before it ever reaches the human.

Execution is deliberately split into a safe sandbox phase and a live phase. `agentic/dag_executor.py::DAGExecutor.execute` orchestrates steps through `capabilities/sandbox.py::Sandbox.run`, which isolates commands with resource limits, while `capabilities/tools.py::ToolRegistry.call` dispatches the actual tool actions. If code-based verification fails, `agentic/plan_run.py::PlanRunMixin._execute_plan` repairs only the failed steps, looping back at most three times. Once sandbox verification passes, the `interface/approval.py::ApprovalGate.ask` presents a single decision card to the human; it fails closed on timeout. Only approved actions proceed to live execution, with rollback on failure. Finally, `agentic/learn_cycle.py::run_learn_cycle` and `agentic/dag_store.py::DagStore.save` persist the DAG and promote newly created skills through the candidate-to-trusted lifecycle in `capabilities/skill_lifecycle.py`, so future similar goals reuse and adapt proven workflows.