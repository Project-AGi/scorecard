# Architecture

## Diagram

```mermaid
flowchart TD
    A["User goal<br/>src/system/main.py: main()"] --> B["Runtime construction<br/>src/system/runtime.py"]
    B --> C{"Mode?"}
    C -->|"Ask / interview"| D["InterviewRunner<br/>src/agentic/interview.py"]
    C -->|"Plan mode (default)"| E["GoalRunner.run()<br/>src/agentic/loop.py"]
    C -->|"Execute mode"| E
    D --> F["Spec<br/>src/agentic/spec.py"]
    F --> G{"Spec verified?"}
    G -->|"No"| D
    G -->|"Yes"| E
    E --> H["Research and recall<br/>src/agentic/research.py + src/memory/memory.py"]
    H --> I["PlanningMixin._plan()<br/>src/agentic/planning.py"]
    I --> J["DAG<br/>src/agentic/dag.py"]
    J --> K["PlanRunMixin._execute_plan()<br/>src/agentic/plan_run.py"]
    K --> L["DAGExecutor.execute()<br/>src/agentic/dag_executor.py"]
    L --> M["Sandbox + ToolRegistry<br/>src/capabilities/sandbox.py + src/capabilities/tools.py"]
    M --> N["verify_plan()<br/>src/agentic/verify.py"]
    N --> O{"Step / plan verified?"}
    O -->|"No, attempts remain"| P["Repair / replan<br/>src/agentic/loop.py"]
    P --> L
    O -->|"Yes"| Q{"Human approval?"}
    Q -->|"ApprovalGate<br/>src/interface/approval.py"| R["Live actions<br/>GoalRunner.run(live_actions)"]
    Q -->|"Reject / timeout"| S["Stop / fail closed"]
    R --> T["Learn: persist DAG and memory<br/>src/agentic/dag_store.py + src/memory/memory.py"]
    T --> U["Adapt for next goal<br/>src/agentic/adapt.py"]
    U --> H
```

## How it works

Aidon starts from a single user goal supplied through `src/system/main.py`. Runtime helpers in `src/system/runtime.py` construct the model client, sandbox, approval gate, memory, governor, and researcher, then hand control to the goal loop. The default path is Plan mode, in which `GoalRunner` in `src/agentic/loop.py` coordinates planning, execution, verification, approval, and learning. Ask mode instead begins with `InterviewRunner` in `src/agentic/interview.py`, which conversationally collects missing requirements and produces a verified `Spec` from `src/agentic/spec.py` before planning begins, so underspecified goals do not proceed on assumptions.

Planning is research-aware and memory-aware. `Researcher` in `src/agentic/research.py` gathers sourced facts, while `Memory` in `src/memory/memory.py` recalls past episodes and knowledge. `PlanningMixin` in `src/agentic/planning.py` turns the goal, spec, research, and recalled context into a plan, represented as a directed acyclic graph in `src/agentic/dag.py` with dependencies, deliverables, and acceptance criteria. `DAGExecutor` in `src/agentic/dag_executor.py` executes nodes in dependency order with checkpoints for resume, delegating concrete work to the `Sandbox` and `ToolRegistry` in `src/capabilities/sandbox.py` and `src/capabilities/tools.py`.

Verification is evidence-based rather than asserted. `verify_plan` in `src/agentic/verify.py` checks deliverables and criteria against the work directory, and `PlanRunMixin` in `src/agentic/plan_run.py` coordinates validation, repair, and execution. Failed steps loop back for repair or replanning, bounded by attempt limits, so only failed work is retried. Before any live, side-effecting action, `ApprovalGate` in `src/interface/approval.py` presents one decision to the human and fails closed on timeout or rejection. Approved work then runs live, after which successful workflows are persisted through `DagStore` in `src/agentic/dag_store.py` and memory, allowing `adapt.py` to adapt a saved DAG to a similar future goal instead of planning from scratch.