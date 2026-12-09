# Architecture

Aidon is an autonomous AI agent whose entire purpose is to take one user goal and carry it to completion safely. "Safely" is not an afterthought here: it is woven into every stage of the flow via sandboxing, code-based verification, a human approval gate that fails closed, and a learn-what-worked cycle so the agent gets cheaper and faster over time. The architecture is organized as a pipeline of phases, but it is really a control loop: plan, execute, verify, decide, learn — with explicit branches and retries at each junction.

## Diagram

```mermaid
flowchart TD
    A[main.py<br/>system/main.py] -->|parse args, build runtime| B[GoalRunner.run()<br/>agentic/loop.py]
    B --> C{Choose mode}

    C -->|Ask mode| D[InterviewRunner.start_from_message()<br/>agentic/interview.py]
    D --> E[InterviewRunner._reply()<br/>agentic/interview.py]
    E --> F{Spec verified?}
    F -->|missing details| E
    F -->|verified| G[Spec.verify()<br/>agentic/spec.py]
    G --> H[Spec.spec_sheet()<br/>agentic/spec.py]

    C -->|Plan mode| I[PlanningMixin._plan()<br/>agentic/planning.py]
    H --> I
    C -->|Execute mode| I

    I --> J{_research_and_replan()<br/>agentic/planning.py}
    J --> K{Research needed?}
    K -->|yes| L[Researcher.research()<br/>agentic/research.py]
    L --> J
    K -->|no| M[DAG.validate()<br/>agentic/dag.py]

    M --> N{DAG acyclic &amp; consistent?}
    N -->|no| I
    N -->|yes| O[verify_plan()<br/>agentic/verify.py]

    O --> P{Plan criteria met?}
    P -->|no| I
    P -->|yes| Q[PlanRunMixin._execute_plan()<br/>agentic/plan_run.py]

    Q --> R[DAGExecutor.execute()<br/>agentic/dag_executor.py]
    R --> S{Step succeeded?}
    S -->|no, under limit| T[repair<br/>MAX_ATTEMPTS / MAX_PLAN_REPAIRS<br/>run_types.py]
    T --> R
    S -->|yes| U[ToolDispatchMixin<br/>agentic/tool_dispatch.py]

    U --> V[ToolRegistry.call()<br/>capabilities/tools.py]
    V --> W[Sandbox.run()<br/>capabilities/sandbox.py]

    W --> X{Live action required?}
    X -->|no, sandbox only| Y[verify.py verification]
    X -->|yes| Z[ApprovalGate.ask()<br/>interface/approval.py]

    Z --> AA{Human decision}
    AA -->|reject| AB[rollback<br/>verify.py / plan_run.py]
    AA -->|timeout| AB
    AA -->|approve| Y

    Y --> AC{Verification passed?}
    AC -->|no| AB
    AB --> AD{Repairable?}
    AD -->|yes| T
    AD -->|no| AE[RunFinalizationMixin<br/>agentic/run_finalization.py]

    AC -->|yes| AF[DagStore.learn()<br/>agentic/dag_store.py]
    AF --> AG[run_learn_cycle()<br/>agentic/learn_cycle.py]
    AG --> AH[Memory.recall()<br/>memory/memory.py]
    AH --> AI[adapt_dag()<br/>agentic/adapt.py]
    AI --> AJ[PluginRegistry.adopt()<br/>capabilities/plugins.py]
    AJ --> AK[LifecycleStore<br/>capabilities/skill_lifecycle.py]
    AK --> AE
    AE --> AL[GoalRunner._composed_plan()<br/>agentic/loop.py]
    AL --> C
```

## How it works

The entry point is `system/main.py`, which builds the runtime (config, model client, sandbox, memory, approval gate) and hands control to `GoalRunner.run()` in `agentic/loop.py`. This runner is the orchestrator: it composes several mixins, each responsible for one phase of the lifecycle — planning, execution, repair, tool dispatch, and finalization.

First the agent chooses a mode. In **Ask mode** it interviews the user through `InterviewRunner` until a `Spec` is verified, producing a spec sheet via `Spec.verify()` and `Spec.spec_sheet()`. In **Plan mode** (the default) or **Execute mode** it proceeds straight to planning.

Planning happens in `PlanningMixin._plan()`, which emits a `DAG` (from `agentic/dag.py`) of steps with dependencies, deliverables, and acceptance criteria rather than a flat list. If the plan needs grounding, `_research_and_replan()` calls `Researcher.research()` to gather facts with sources, then replans — looping until research is satisfied. The DAG is validated for acyclicity and consistency, and `verify_plan()` checks deliverables against criteria by code, not by model assertion.

Execution is coordinated by `PlanRunMixin._execute_plan()` and carried out by `DAGExecutor.execute()`, which supports parallel workers and crash-resume checkpoints. Steps run inside `Sandbox.run()` through `ToolRegistry.call()` — the only tools the loop executes directly. Failed steps loop back to repair, at most `MAX_ATTEMPTS` times per `run_types.py`.

Before anything live, `ApprovalGate.ask()` presents a single decision card to the human. It fails closed on timeout: reject or timeout both route to rollback. Only approved actions go live, then `verify.py` re-checks the outcome; failure triggers rollback and, if repairable, another repair attempt.

After a successful run, `DagStore.learn()` persists the DAG and `run_learn_cycle()` consolidates the skill library. `Memory.recall()` and `adapt_dag()` let future similar goals reuse and adapt past workflows, closing the learning loop. A `Governor` (from `agentic/governor.py`) caps calls, tokens, and learns per conversation and fails closed, keeping the agent's autonomy within the owner's consent.