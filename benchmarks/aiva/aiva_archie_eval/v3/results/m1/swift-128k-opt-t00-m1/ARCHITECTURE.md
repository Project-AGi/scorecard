# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal"] --> M["src/system/main.py: main"]
    M --> CFG["src/system/config.py: Config.load"]
    M --> RT["src/system/runtime.py: _cli_gate"]
    M --> MC["src/system/model_client.py: ModelClient"]
    M --> GR["src/agentic/loop.py: GoalRunner.run"]

    RT --> AG0["src/interface/approval.py: ApprovalGate.ask"]
    RT --> SB0["src/capabilities/sandbox.py: Sandbox"]

    GR --> IV["src/agentic/interview.py: InterviewRunner.start_from_message"]
    IV --> SP["src/agentic/spec.py: Spec.verify"]

    GR --> RE["src/agentic/research.py: Researcher.research"]
    GR --> PL["src/agentic/planning.py: PlanningMixin._plan"]

    PL --> MEM["src/memory/memory.py: Memory.recall"]
    MEM --> ST["src/memory/stores.py: make_store"]

    PL --> DAG["src/agentic/dag.py: DAG"]
    DAG --> AD["src/agentic/adapt.py: adapt_experience"]
    AD --> DS["src/agentic/dag_store.py: DagStore.learn"]

    GR --> PR["src/agentic/plan_run.py: PlanRunMixin._execute_plan"]
    PR --> DE["src/agentic/dag_executor.py: DAGExecutor.execute"]
    DE --> SB["src/capabilities/sandbox.py: Sandbox.run"]
    SB --> TO["src/capabilities/tools.py: ToolRegistry.call"]
    TO --> PLG["src/capabilities/plugins.py: PluginRegistry.call"]
    PLG --> SL["src/capabilities/skill_lifecycle.py: LifecycleStore.state"]

    PR --> VF["src/agentic/verify.py: verify_plan"]
    VF -->|pass| AP["src/interface/approval.py: ApprovalGate.ask"]
    VF -->|fail and attempts remain| PR

    AP -->|approved| LIVE["src/agentic/loop.py: GoalRunner.run live actions"]
    AP -->|rejected or timeout| STOP["src/agentic/loop.py: GoalRunner.run stop"]

    LIVE --> FIN["src/agentic/loop.py: GoalRunner.run finalize"]
    FIN --> DS
    FIN --> LC["src/agentic/learn_cycle.py: run_learn_cycle"]
    LC --> GOV["src/agentic/governor.py: Governor.check"]
    GOV -->|within limits| FIN
    GOV -->|limit exceeded| STOP
```

## How it works

Aidon starts from a user goal entered through the command line, WebUI, or messaging surface. `src/system/main.py` parses the request, loads configuration from `src/system/config.py`, and uses `src/system/runtime.py` to prepare shared runtime objects, including the approval gate and sandbox. The core execution engine is `GoalRunner.run` in `src/agentic/loop.py`, which coordinates the goal lifecycle.

Before planning, Aidon can run an interview through `src/agentic/interview.py` to turn a vague request into a verified specification represented by `src/agentic/spec.py`. Research is performed by `src/agentic/research.py`, while planning is handled by `src/agentic/planning.py`. Planning may consult memory through `src/memory/memory.py` and the storage adapters in `src/memory/stores.py`. Workflows are represented as DAGs in `src/agentic/dag.py`, can be adapted from prior experience using `src/agentic/adapt.py`, and can be persisted through `src/agentic/dag_store.py`.

Execution is coordinated by `src/agentic/plan_run.py`, which drives the DAG executor in `src/agentic/dag_executor.py`. Steps run inside the sandbox defined by `src/capabilities/sandbox.py`, and tool calls are dispatched through `src/capabilities/tools.py` and, where relevant, `src/capabilities/plugins.py`. Skill state is tracked by `src/capabilities/skill_lifecycle.py`. After execution, `src/agentic/verify.py` checks the result against criteria. If verification fails and attempts remain, the flow loops back to execution for repair. If verification passes, the human approval gate in `src/interface/approval.py` decides whether the live action may proceed. Approved work is finalized by `GoalRunner`, which can persist learned DAGs and trigger the learning cycle in `src/agentic/learn_cycle.py`, bounded by the governor in `src/agentic/governor.py`.