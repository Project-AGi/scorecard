# Architecture

## Diagram

```mermaid
flowchart TD
    U["User goal"] --> M["src/system/main.py<br/>main()"]
    M --> R["src/system/runtime.py<br/>_make_memory / _make_governor / _run_sandbox"]
    R --> G["src/agentic/loop.py<br/>GoalRunner.run()"]

    G --> MODE{"Mode?"}
    MODE -->|Ask| I["src/agentic/interview.py<br/>InterviewRunner.start_from_message()"]
    I --> SPEC_OK{"Spec verified?"}
    SPEC_OK -->|no| I
    SPEC_OK -->|yes| S["src/agentic/spec.py<br/>Spec.verify()"]
    S --> G
    MODE -->|Plan / Execute| G

    G --> MC["src/system/model_client.py<br/>ModelClient.chat()"]
    G --> MEM["src/memory/memory.py<br/>Memory.recall()"]
    MEM --> ST["src/memory/stores.py<br/>make_store()"]
    G --> RES["src/agentic/research.py<br/>Researcher.research()"]
    G --> PL["src/agentic/planning.py<br/>PlanningMixin._plan()"]
    PL --> DAG["src/agentic/dag.py<br/>DAG"]
    DAG --> EX["src/agentic/dag_executor.py<br/>DAGExecutor.execute()"]
    EX --> TR["src/capabilities/tools.py<br/>ToolRegistry.call()"]
    TR --> SB["src/capabilities/sandbox.py<br/>Sandbox.run()"]
    EX --> PR["src/capabilities/plugins.py<br/>PluginRegistry.call()"]
    PR --> SB

    EX --> VR["src/agentic/verify.py<br/>verify_plan()"]
    VR --> VOK{"Verification passed?"}
    VOK -->|no, attempts remain| EX
    VOK -->|yes| AP["src/interface/approval.py<br/>ApprovalGate.ask()"]

    AP --> AD{"Decision?"}
    AD -->|approve| LIVE["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan()"]
    AD -->|reject / timeout| END["Run ends without live action"]
    LIVE --> VR
    VR --> LOK{"Live verification passed?"}
    LOK -->|no| LIVE
    LOK -->|yes| DONE["Goal complete"]

    DONE --> LEARN["src/agentic/dag_store.py<br/>DagStore.learn()"]
    DONE --> MEMW["src/memory/memory.py<br/>Memory.record()"]
    DONE --> LIFE["src/capabilities/skill_lifecycle.py<br/>LifecycleStore.record_success()"]
    LEARN --> LC["src/agentic/learn_cycle.py<br/>run_learn_cycle()"]
```

## How it works

Aidon starts from a user goal entered through the command line, WebUI, or messaging surface. `src/system/main.py` parses the request and uses `src/system/runtime.py` to construct the runtime dependencies: memory, governor, sandbox, approval gate, and model client. The central executor is `GoalRunner` in `src/agentic/loop.py`, which coordinates the goal loop.

If the user chooses Ask mode, `InterviewRunner` in `src/agentic/interview.py` asks clarifying questions until a `Spec` in `src/agentic/spec.py` is verified. Plan mode and Execute mode proceed with planning. `GoalRunner` can consult `Memory` in `src/memory/memory.py`, which uses the store adapters in `src/memory/stores.py`, and can call `Researcher` in `src/agentic/research.py` to gather sourced facts. `PlanningMixin` in `src/agentic/planning.py` builds a plan, represented as a `DAG` in `src/agentic/dag.py`.

Execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and `DAGExecutor` in `src/agentic/dag_executor.py`. Steps run through `ToolRegistry` in `src/capabilities/tools.py` and `PluginRegistry` in `src/capabilities/plugins.py`, with isolated command execution performed by `Sandbox` in `src/capabilities/sandbox.py`. Results are checked by `verify_plan` in `src/agentic/verify.py`. Failed steps can be repaired within bounded attempts. Before live action, `ApprovalGate` in `src/interface/approval.py` asks the human for approval and fails closed on timeout. After approval, live execution is verified again. On success, the run can persist reusable workflows through `DagStore` in `src/agentic/dag_store.py`, record memory, update skill lifecycle state in `src/capabilities/skill_lifecycle.py`, and support the idle learning cycle in `src/agentic/learn_cycle.py`.