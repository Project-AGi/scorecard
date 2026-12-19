# Architecture

## Diagram

```mermaid
flowchart TD
    User["User goal — chat, CLI, WhatsApp, or Slack"]
    Main["src/system/main.py — main()"]
    Runtime["src/system/runtime.py — runtime construction"]
    GoalRunner["src/agentic/loop.py — GoalRunner.run()"]
    Interview["src/agentic/interview.py — InterviewRunner"]
    Spec["src/agentic/spec.py — Spec.verify()"]
    Memory["src/memory/memory.py — Memory.recall()"]
    Research["src/agentic/research.py — Researcher.research()"]
    Planning["src/agentic/planning.py — PlanningMixin._plan()"]
    DAG["src/agentic/dag.py — DAG"]
    DagExecutor["src/agentic/dag_executor.py — DAGExecutor"]
    PlanRun["src/agentic/plan_run.py — PlanRunMixin._execute_plan()"]
    Sandbox["src/capabilities/sandbox.py — Sandbox.run()"]
    Tools["src/capabilities/tools.py — ToolRegistry"]
    Verify["src/agentic/verify.py — verify_plan()"]
    Approval["src/interface/approval.py — ApprovalGate.ask()"]
    Learn["src/agentic/dag_store.py — DagStore.learn()"]
    Adapt["src/agentic/adapt.py — adapt_experience()"]
    Governor["src/agentic/governor.py — Governor.check()"]
    ModelClient["src/system/model_client.py — ModelClient"]

    User --> Main
    Main --> Runtime
    Runtime --> GoalRunner
    Runtime --> Governor
    GoalRunner --> ModelClient

    GoalRunner -->|Ask mode| Interview
    Interview --> Spec
    Spec -->|verified spec| GoalRunner
    GoalRunner -->|Plan or Execute mode| Memory
    GoalRunner --> Research
    Memory --> Planning
    Research --> Planning
    Planning --> DAG
    DAG --> DagExecutor
    DagExecutor --> PlanRun
    PlanRun --> Tools
    Tools --> Sandbox
    Sandbox --> Verify
    Verify -->|failed step| PlanRun
    PlanRun -->|sandbox steps complete| Approval
    Approval -->|approved| GoalRunner
    Approval -->|rejected or timeout| GoalRunner
    GoalRunner --> Learn
    Learn --> Memory
    Memory -->|similar past workflow| Adapt
    Adapt --> Planning
    DagExecutor -->|resume| DagExecutor
```

## How it works

Aidon starts from a single user goal supplied through chat, the command line, WhatsApp, or Slack. `src/system/main.py` is the entry point, and `src/system/runtime.py` builds the shared runtime objects used for a run, including the approval gate, sandbox, memory, governor, and researcher. The central coordinator is `GoalRunner` in `src/agentic/loop.py`. It receives the goal and, where applicable, a verified spec, research report, and approved live actions, then drives planning, sandbox execution, verification, approval, and learning through its mixin components.

Before planning, Aidon may clarify the goal. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` conducts a conversation and produces a `Spec` in `src/agentic/spec.py`; the spec is verified before it becomes the basis for planning. In Plan or Execute mode, the runner instead gathers context from `Memory` in `src/memory/memory.py` and from `Researcher` in `src/agentic/research.py`, so recalled episodes and sourced research can inform the plan. `PlanningMixin` in `src/agentic/planning.py` then builds a plan, represented as a directed acyclic graph of dependent steps with deliverables and acceptance criteria using `DAG` in `src/agentic/dag.py`.

Execution is deliberately separated from live action. `PlanRunMixin` in `src/agentic/plan_run.py` coordinates plan execution, while `DAGExecutor` in `src/agentic/dag_executor.py` runs DAG nodes and supports checkpointed resume. Steps run through `ToolRegistry` in `src/capabilities/tools.py` and `Sandbox` in `src/capabilities/sandbox.py`, keeping work in an isolated workdir. After execution, `verify_plan` in `src/agentic/verify.py` checks deliverables against criteria using evidence rather than model assertion. A failed step loops back to execution for repair, bounded by the attempt limits defined in `src/agentic/run_types.py`.

Only after sandbox work is verified does the flow reach the human decision point. `ApprovalGate` in `src/interface/approval.py` asks for approval before any live action, and the gate is fail-closed: rejection or timeout means no approved live action proceeds. The `Governor` in `src/agentic/governor.py` separately enforces file-based caps on calls, tokens, and learns, failing closed when limits are exceeded. `ModelClient` in `src/system/model_client.py` provides the common interface through which model phases such as planning, repair, and verification obtain model responses.

When a run succeeds, its workflow is learned rather than discarded. `DagStore` in `src/agentic/dag_store.py` persists eligible DAGs, and `Memory` records the episode for future recall. On a later, similar goal, `adapt_experience` in `src/agentic/adapt.py` adapts a saved workflow instead of replaying it blindly, feeding the adapted plan back into planning. This closes the loop: goals become verified specs, plans become sandboxed and verified steps, approved actions become live results, and successful workflows become reusable knowledge for the next goal.