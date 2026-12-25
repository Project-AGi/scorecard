# Architecture

Aidon is a goal-execution agent whose runtime is organized around a single goal loop: a user goal enters through a front end, is interpreted into a mode, is researched and planned as a DAG, is executed inside a sandbox, is verified by code, is released only after human approval, and is then learned into memory and reusable DAG artifacts. The entry point is `src/system/main.py`, which starts the system and hands the goal to `src/agentic/loop.py`, specifically `GoalRunner.run()`. `GoalRunner` is the coordinator for the run: it receives the goal, spec, research report, memory, sandbox, approval gate, model client, tools, and execution context, and it drives the subsequent phases.

The architecture is deliberately split between planning, execution, verification, approval, and learning. Planning is not a free-form list; it is represented as a DAG in `src/agentic/dag.py`, with nodes, dependencies, deliverables, and acceptance criteria. Execution is constrained by the sandbox in `src/capabilities/sandbox.py` and the tool registry in `src/capabilities/tools.py`, so the agent does not act directly on the host by default. Verification is evidence-based through `src/agentic/verify.py`, which checks deliverables and criteria rather than accepting model assertions. Approval is a separate human gate in `src/interface/approval.py`, and the gate fails closed on timeout or rejection. Learning is persisted through `src/agentic/dag_store.py`, `src/memory/memory.py`, and skill lifecycle records in `src/capabilities/skill_lifecycle.py`, so successful workflows can be recalled and adapted for later goals.

This separation keeps the system safe and inspectable: the model can propose and repair work, but live action is bounded by sandboxing, verification, and explicit human consent.

## Diagram

```mermaid
flowchart TD
    U["User goal"] --> M["src/system/main.py main()"]
    M --> CFG["src/system/config.py Config.load()"]
    M --> RT["src/system/runtime.py runtime helpers"]
    M --> R["src/agentic/loop.py GoalRunner.run()"]
    R --> MC["src/system/model_client.py ModelClient.chat()"]
    R --> MEM["src/memory/memory.py Memory.recall()"]
    R --> MODE{"Mode?"}
    MODE -->|Ask| I["src/agentic/interview.py InterviewRunner.start_from_message()"]
    I --> SPEC["src/agentic/spec.py Spec.verify()"]
    SPEC --> R
    MODE -->|Plan| PLAN["src/agentic/planning.py PlanningMixin._plan()"]
    MODE -->|Execute| EXEC["src/agentic/plan_run.py PlanRunMixin._execute_plan()"]
    MEM --> PLAN
    R --> RES["src/agentic/research.py Researcher.research()"]
    RES --> PLAN
    PLAN --> DAG["src/agentic/dag.py DAG"]
    DAG --> DAGE["src/agentic/dag_executor.py DAGExecutor.execute()"]
    EXEC --> DAG
    DAGE --> TOOLS["src/capabilities/tools.py ToolRegistry.call()"]
    TOOLS --> SB["src/capabilities/sandbox.py Sandbox.run()"]
    DAGE --> VERIFY["src/agentic/verify.py verify_plan()"]
    VERIFY --> VERDICT{"Verification passed?"}
    VERDICT -->|no - repair attempts remain| EXEC
    VERDICT -->|yes| APPROVE["src/interface/approval.py ApprovalGate.ask()"]
    APPROVE --> DECISION{"Human decision?"}
    DECISION -->|approve| LIVE["src/capabilities/execution.py live execution"]
    DECISION -->|reject or timeout| FINAL["src/agentic/run_finalization.py RunFinalizationMixin"]
    LIVE --> VERIFY
    LIVE --> LEARN["src/agentic/dag_store.py DagStore.learn()"]
    LEARN --> SKILL["src/capabilities/skill_lifecycle.py LifecycleStore.record_success()"]
    LEARN --> FINAL
```

## How it works

Aidon begins when a user provides a goal through a supported interface. The system loads configuration and runtime state, then enters the goal loop in `src/agentic/loop.py`. From there, Aidon chooses an execution mode. In Ask mode, the interview runner asks clarifying questions and produces a verified spec. In Plan mode, the planning mixin builds a DAG using memory context, research findings, and the model client. In Execute mode, the plan is sent directly to the execution coordinator.

The DAG is executed by the DAG executor, which dispatches work through the tool registry and sandbox. The sandbox isolates commands and resources, while the verifier checks the produced deliverables against explicit criteria. If verification fails, control returns to the plan execution coordinator for repair, subject to the run’s attempt limits. Once verification succeeds, the approval gate asks the human for a decision. Only an explicit approval allows live execution. Rejection or timeout fails closed and moves the run toward finalization.

After live execution, Aidon verifies the live result and persists what was learned. Successful DAG structure is stored for recall, skill lifecycle records are updated, and the run is finalized. This creates a loop over time: later goals can reuse and adapt previously successful workflows rather than starting from scratch each time.