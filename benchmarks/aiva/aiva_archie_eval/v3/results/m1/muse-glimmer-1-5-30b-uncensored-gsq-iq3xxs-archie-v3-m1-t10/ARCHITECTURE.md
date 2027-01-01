# Architecture

Aidon is an autonomous agent built around a single goal-execution loop: a user states a goal in plain language, Aidon interviews or researches when needed, plans the work as a DAG, executes it first in a sandbox, verifies the deliverables by code, asks a human to approve any live action, and then learns from the successful run. The implementation is organized into `src/system/` for entry points, configuration, and model access; `src/agentic/` for the goal loop, planning, DAG handling, research, and verification; `src/capabilities/` for sandbox execution, tools, and plugins; `src/interface/` for approval and user surfaces; and `src/memory/` for recall and persistence.

## Diagram

```mermaid
flowchart TD
    User["User goal<br/>chat / WhatsApp / Slack / CLI"] --> Main["src/system/main.py<br/>main()"]
    Main --> Runtime["src/system/runtime.py<br/>_make_memory / _make_governor<br/>_make_web_researcher / _run_sandbox"]
    Runtime --> Runner["src/agentic/loop.py<br/>GoalRunner.run()"]
    Runner --> Model["src/system/model_client.py<br/>ModelClient / HttpModelClient"]
    Runner --> Mode{"Ask mode?<br/>InterviewRunner"}
    Mode -->|Yes| Interview["src/agentic/interview.py<br/>InterviewRunner.start_from_message()"]
    Mode -->|No / spec attached| SpecLoad["src/agentic/interview.py<br/>load_attached_spec()"]
    Interview --> Spec["src/agentic/spec.py<br/>Spec.verify()"]
    SpecLoad --> Spec
    Spec --> SpecOK{"Spec verified?"}
    SpecOK -->|No| Interview
    SpecOK -->|Yes| Research["src/agentic/research.py<br/>Researcher.research()<br/>runtime.make_deep_researcher()"]
    Research --> MemoryRecall["src/memory/memory.py<br/>Memory.recall() / recall_both()"]
    MemoryRecall --> Planning["src/agentic/planning.py<br/>PlanningMixin._plan()"]
    Planning --> DAG["src/agentic/dag.py<br/>DAG.validate() / validate_strict()"]
    DAG --> DAGOK{"DAG valid?"}
    DAGOK -->|No| Planning
    DAGOK -->|Yes| PlanRun["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan()"]
    PlanRun --> Executor["src/agentic/dag_executor.py<br/>DAGExecutor.execute()"]
    Executor --> Tools["src/capabilities/tools.py<br/>ToolRegistry.call()"]
    Tools --> Sandbox["src/capabilities/sandbox.py<br/>Sandbox.run()"]
    Sandbox --> Verify["src/agentic/verify.py<br/>verify_plan()"]
    Verify --> Verified{"Verified?"}
    Verified -->|No| Repair["Repair failed steps<br/>MAX_ATTEMPTS / MAX_PLAN_REPAIRS"]
    Repair --> Executor
    Repair -->|Plan needs research| Replan["src/agentic/planning.py<br/>_research_and_replan()"]
    Replan --> Planning
    Verified -->|Yes| Approval["src/interface/approval.py<br/>ApprovalGate.ask()"]
    Approval --> Approved{"Approved?<br/>fail-closed on timeout"}
    Approved -->|No| Runner
    Approved -->|Yes| Live["Live execution<br/>approved live_actions only"]
    Live --> Finalize["src/agentic/run_finalization.py<br/>RunFinalizationMixin"]
    Finalize --> Learn["src/agentic/dag_store.py<br/>DagStore.learn()<br/>src/memory/memory.py Memory.record()"]
    Executor -->|Checkpoint / crash| Resume["src/agentic/dag_executor.py<br/>DAGExecutor.resume()"]
    Resume --> Executor
    Learn --> Done["Goal complete"]
```

## How it works

Execution starts in `src/system/main.py`, which uses `src/system/runtime.py` to construct the model client, memory, governor, web researcher, sandbox, and approval gate before invoking `GoalRunner.run()` in `src/agentic/loop.py`. The runner talks to models through `src/system/model_client.py`, so the same interface can sit over different backends. When details are missing, `InterviewRunner` in `src/agentic/interview.py` conducts a chat interview and produces a `Spec` from `src/agentic/spec.py`; an attached spec sheet can also be loaded and verified. Research then gathers sourced facts through `Researcher` and the deep-researcher factory, while `Memory.recall()` and `recall_both()` bring in relevant past episodes and knowledge.

Planning converts the goal, spec, research, and recalled material into a plan and DAG. `PlanningMixin._plan()` builds the plan, and `DAG.validate()` checks the resulting structure before execution. `PlanRunMixin._execute_plan()` coordinates execution through `DAGExecutor`, which can checkpoint and resume interrupted work. Individual steps run through `ToolRegistry` into `Sandbox.run()`, keeping work isolated before anything goes live. `verify_plan()` checks deliverables and acceptance criteria by code rather than by assertion; failed steps are repaired, with plan-level research and replanning when the original plan itself needs revision.

Only after verification does the human decision point occur. `ApprovalGate.ask()` presents one decision card before live actions, failing closed on timeout, so autonomy does not outrun consent. Approved work is executed live, finalized, and then learned from: successful DAGs are saved through `DagStore.learn()` and recorded in memory, making similar future goals easier to recall, adapt, and reuse instead of planning from scratch every time.