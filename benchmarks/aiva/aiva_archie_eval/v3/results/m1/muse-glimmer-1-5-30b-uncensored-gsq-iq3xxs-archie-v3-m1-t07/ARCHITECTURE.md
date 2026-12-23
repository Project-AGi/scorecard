# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal["User goal"] --> Main["src/system/main.py: main()"]
    Main --> Runtime["src/system/runtime.py: runtime construction"]
    Runtime --> SandboxInit["src/capabilities/sandbox.py: Sandbox"]
    Runtime --> MemoryInit["src/memory/memory.py: Memory"]
    Runtime --> GateInit["src/interface/approval.py: ApprovalGate"]
    Runtime --> ResearchInit["src/system/runtime.py: make_deep_researcher()"]
    Main --> Mode{"Mode?"}
    Mode -->|Ask| Interview["src/agentic/interview.py: InterviewRunner.start_from_message()"]
    Mode -->|Plan or Execute| Runner["src/agentic/loop.py: GoalRunner.run()"]
    Interview --> SpecVerify["src/agentic/spec.py: Spec.verify()"]
    SpecVerify --> SpecDecision{"Spec verified?"}
    SpecDecision -->|Yes| Runner
    SpecDecision -->|No| Interview
    Runner --> MemoryRecall["src/agentic/planning.py: PlanningMixin._memory_context()"]
    MemoryRecall --> MemoryStore["src/memory/memory.py: Memory.recall()"]
    MemoryStore --> Plan["src/agentic/planning.py: PlanningMixin._plan()"]
    Runner --> Plan
    Plan --> ResearchReplan["src/agentic/planning.py: PlanningMixin._research_and_replan()"]
    ResearchReplan --> Researcher["src/agentic/research.py: Researcher.research()"]
    Researcher --> Plan
    Plan --> DagBuild["src/agentic/dag.py: DAG / adapt_dag()"]
    DagBuild --> PlanDecision{"Plan ready?"}
    PlanDecision -->|Replan| Plan
    PlanDecision -->|Yes| ExecutePlan["src/agentic/plan_run.py: PlanRunMixin._execute_plan()"]
    ExecutePlan --> DagExecutor["src/agentic/dag_executor.py: DAGExecutor.execute() / resume()"]
    DagExecutor --> Tools["src/capabilities/tools.py: ToolRegistry.call()"]
    Tools --> SandboxRun["src/capabilities/sandbox.py: Sandbox.run()"]
    SandboxRun --> Verify["src/agentic/verify.py: verify_plan()"]
    Verify --> Verified{"Verified?"}
    Verified -->|No - repair failed steps| ExecutePlan
    Verified -->|Yes| Approval["src/interface/approval.py: ApprovalGate.ask()"]
    Approval --> Approved{"Approved?"}
    Approved -->|No or timeout - fail closed| DoneNoLive["No live action"]
    Approved -->|Yes| LiveExecute["Live execution of approved plan"]
    LiveExecute --> LiveVerify{"Live verification passed?"}
    LiveVerify -->|No - rollback| DoneNoLive
    LiveVerify -->|Yes| Learn["src/agentic/dag_store.py: DagStore.learn()"]
    Learn --> MemoryRecord["src/memory/memory.py: Memory.record()"]
    MemoryRecord --> Completion["Completion"]
```

## How it works

Aidon starts through `src/system/main.py`, whose `main()` entry point imports `GoalRunner` from `src/agentic/loop.py`, the `Sandbox` from `src/capabilities/sandbox.py`, and construction helpers from `src/system/runtime.py`. Those runtime helpers build the shared collaborators for a run: a sandbox, memory, an approval gate, a governor, and optionally a deep researcher. The model behind the run is reached through `src/system/model_client.py`, which provides a common client interface for different model endpoints.

Before planning, Aidon may interview the user. `InterviewRunner` in `src/agentic/interview.py` turns conversation into a `Spec` from `src/agentic/spec.py`; the spec is verified before it is used, and an attached spec sheet can also be loaded. `GoalRunner.run()` then coordinates the main loop. Planning is handled by `PlanningMixin` in `src/agentic/planning.py`: it consults memory context, builds a plan, and can research and replan when evidence is needed. `Researcher` in `src/agentic/research.py` supplies sourced research rather than relying only on model assertions.

Plans are represented as DAGs in `src/agentic/dag.py`, including adaptation of saved workflows to a new goal. Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and, for DAG steps, by `DAGExecutor` in `src/agentic/dag_executor.py`, which supports checkpoints and resume. Tools are dispatched through `ToolRegistry` in `src/capabilities/tools.py` into the isolated `Sandbox`, where work runs before any live action. `verify_plan()` in `src/agentic/verify.py` checks deliverables and acceptance criteria against evidence; failed steps are repaired and the execution loop repeats, rather than restarting everything.

Only after sandbox verification does the human decision gate apply. `ApprovalGate.ask()` in `src/interface/approval.py` asks for approval before live execution, and the gate fails closed on timeout or rejection. Approved work is executed live, verified again, and rolled back on failure. Successful runs are then learned: `DagStore.learn()` in `src/agentic/dag_store.py` persists the workflow, and memory records the outcome, so later similar goals can recall and adapt previous work instead of planning from scratch.