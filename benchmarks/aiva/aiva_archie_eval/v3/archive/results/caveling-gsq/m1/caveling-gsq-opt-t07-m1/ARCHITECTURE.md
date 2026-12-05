# Architecture

## Diagram

```mermaid
flowchart TD
    User([User goal]) --> Entry[src/system/main.py CLI]
    Entry --> Runner[GoalRunner src/agentic/loop.py]
    Runner --> Mode{Mode}
    Mode -->|Ask| Interview[InterviewRunner src/agentic/interview.py]
    Interview --> Spec[Spec src/agentic/spec.py]
    Mode -->|Plan / Execute| Research[Researcher src/agentic/research.py]
    Spec --> Research
    Research --> Plan[PlanningMixin src/agentic/planning.py]
    Plan --> DAG[DAG src/agentic/dag.py]
    DAG --> Exec[DAGExecutor src/agentic/dag_executor.py]
    Exec --> Verify{verify_plan src/agentic/verify.py}
    Verify -->|fail, attempts left| Repair[Repair / replan]
    Repair --> Exec
    Verify -->|pass| Gate{ApprovalGate src/interface/approval.py}
    Gate -->|approve| Live[Live execution]
    Gate -->|reject / timeout| Stop[Stop — fail closed]
    Live --> Learn[learn_cycle src/agentic/learn_cycle.py]
    Learn --> Memory[Memory src/memory/memory.py]
    Memory --> Runner
```

## How it works

Aidon's entry point is `src/system/main.py`, which wires together a `ModelClient` (HTTP/native/Meta API), a `Sandbox`, an `ApprovalGate`, memory (`_make_memory` in `src/system/runtime.py`), and a `GoalRunner` from `src/agentic/loop.py`. The runner is the central coordinator: it accepts a goal, a spec, research context, and live actions, and drives the plan → execute → verify → approve → learn loop.

Mode selection happens first. Plan mode is the default; Ask mode routes through `InterviewRunner` (`src/agentic/interview.py`), which asks questions and produces a verified `Spec` (`src/agentic/spec.py`) that can also come from an attached spec sheet. Research then runs via `Researcher` (`src/agentic/research.py`), fetching facts with sources rather than model assertions. A `PlanningMixin` (`src/agentic/planning.py`) builds the plan from the goal, spec, research context, and memory context, producing steps with deliverables and acceptance criteria.

The plan is represented as a directed acyclic graph (`DAG` / `DAGNode`, `src/agentic/dag.py`), validated and topologically ordered, then executed by `DAGExecutor` (`src/agentic/dag_executor.py`) with checkpoints for crash-resume. Execution happens in the sandbox (`src/capabilities/sandbox.py`, tools via `src/capabilities/tools.py`). After execution, `verify_plan` (`src/agentic/verify.py`) checks deliverables and criteria against the workdir — evidence, not assertion. Failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`), with plan repairs capped (`MAX_PLAN_REPAIRS`); this is the main loop back in the flow. On pass, a human `ApprovalGate` (`src/interface/approval.py`) decides before any live action; the gate fails closed on timeout. Approved live actions execute, with rollback on failure. Finally, the run learns: `src/agentic/learn_cycle.py` consolidates the skill library, and results are persisted in memory (`src/memory/memory.py`, SQLite+FAISS or Qdrant stores), so a similar goal can recall and adapt a prior workflow (`src/agentic/adapt.py`).

Supporting pieces include the governor (`src/agentic/governor.py`) for caps, skill lifecycle (`src/capabilities/skill_lifecycle.py`), plugin adoption (`src/capabilities/plugins.py`), and the DAG store (`src/agentic/dag_store.py`) for the WebUI editor. Memory is hybrid: SQLite/FAISS or Qdrant points with dense and sparse ranking, with hybrid recall over episodes and knowledge. The whole system is file-based and local-first; no central Aidon-hosted service.