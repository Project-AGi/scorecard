# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal — chat, WhatsApp, Slack, or CLI"] --> Main["src/system/main.py — main()"]
    Main --> Runtime["src/system/runtime.py — _run_sandbox, _cli_gate, _make_governor, _make_memory"]
    Runtime --> Runner["src/agentic/loop.py — GoalRunner.run(goal)"]
    Runner --> Mode{"Mode: Ask interview or Plan / Execute?"}

    Mode -->|Ask| Interview["src/agentic/interview.py — InterviewRunner"]
    Interview --> SpecCheck{"Spec verified by src/agentic/spec.py — Spec.verify()?"}
    SpecCheck -->|No| Interview
    SpecCheck -->|Yes| Research
    Mode -->|Plan / Execute| Research

    Research["src/agentic/research.py — Researcher.research() and PlanningMixin._memory_context()"] --> Memory["src/memory/memory.py — Memory.recall()"]
    Memory --> Plan["src/agentic/planning.py — PlanningMixin._plan()"]
    Plan --> Dag["src/agentic/dag.py — DAG / Plan with steps, deliverables, and acceptance criteria"]
    Dag --> AdaptCheck{"Reusable experience found in src/agentic/dag_store.py / src/agentic/adapt.py?"}
    AdaptCheck -->|Yes| Adapt["src/agentic/adapt.py — adapt_experience() / DAG.adapt_dag()"]
    Adapt --> ExecutePlan
    AdaptCheck -->|No| ExecutePlan["src/agentic/plan_run.py — PlanRunMixin._execute_plan()"]

    ExecutePlan --> DagExec["src/agentic/dag_executor.py — DAGExecutor.execute() / resume()"]
    DagExec --> Sandbox["src/capabilities/sandbox.py — Sandbox.run()"]
    Sandbox --> Tools["src/capabilities/tools.py — ToolRegistry.call()"]
    Tools --> Verify["src/agentic/verify.py — verify_plan()"]
    Verify --> VerifyCheck{"Deliverables and criteria verified?"}
    VerifyCheck -->|No, attempts remain| Repair["Repair only failed steps — MAX_ATTEMPTS in src/agentic/run_types.py"]
    Repair --> DagExec
    VerifyCheck -->|No, attempts exhausted| Fail["Run report — failed"]
    VerifyCheck -->|Yes| Approval["src/interface/approval.py — ApprovalGate.ask()"]
    Approval --> ApproveCheck{"Human approves live action?"}
    ApproveCheck -->|No / timeout| Fail
    ApproveCheck -->|Yes| Live["Live execution of approved actions only"]
    Live --> LiveVerify{"Live result verified?"}
    LiveVerify -->|No| Rollback["Rollback on failure"]
    Rollback --> Fail
    LiveVerify -->|Yes| Learn["src/agentic/dag_store.py — DagStore.learn() and Memory.record()"]
    Learn --> Done["Goal complete"]
```

## How it works

Aidon starts from a single user goal supplied through the command line, WebUI, or messaging surface. `src/system/main.py` is the entry point: it builds the runtime through helpers in `src/system/runtime.py`, which construct the sandbox, approval gate, governor, and memory store before handing control to `GoalRunner.run()` in `src/agentic/loop.py`. The model client in `src/system/model_client.py` provides the shared interface through which the runner talks to the configured reasoning model, so planning, interviewing, and repair all go through the same client abstraction rather than ad hoc calls.

When Ask mode is chosen, `InterviewRunner` in `src/agentic/interview.py` interviews the user and turns the answers into a `Spec` in `src/agentic/spec.py`. Only a verified spec proceeds; otherwise the interview continues. In Plan mode, the goal goes directly into research and recall. `Researcher` fetches source-backed facts, while `PlanningMixin._memory_context()` and `Memory.recall()` in `src/memory/memory.py` retrieve prior episodes and knowledge, so the planner works from evidence rather than a bare prompt.

Planning produces a DAG, not a loose list. `PlanningMixin._plan()` builds steps with dependencies, deliverables, and acceptance criteria, and `DAG` in `src/agentic/dag.py` can validate, order, and adapt that structure. When a past workflow is eligible, `adapt_experience()` and `DAG.adapt_dag()` reshape it for the new goal instead of replaying it blindly, and `DagStore` persists successful workflows for later reuse.

Execution is deliberately separated from approval. `PlanRunMixin._execute_plan()` and `DAGExecutor` run nodes, with checkpoint and resume support, while `Sandbox.run()` executes commands in an isolated workdir and `ToolRegistry` exposes the sandbox tools. After each attempt, `verify_plan()` checks deliverables against criteria by code. Failed steps loop back for repair, bounded by `MAX_ATTEMPTS`, rather than restarting the whole run.

Only after verification does the human decide. `ApprovalGate.ask()` presents one decision before any live action and fails closed on timeout or rejection. Approved actions then run live, are verified again, and roll back on failure. Successful runs finish by learning: the DAG and experience are persisted through `DagStore` and memory, so the next similar goal can recall, adapt, and reuse them instead of planning from scratch.