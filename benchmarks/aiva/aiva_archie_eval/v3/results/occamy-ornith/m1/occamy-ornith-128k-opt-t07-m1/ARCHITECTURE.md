# Architecture

Aidon is an autonomous AI agent that takes a single natural-language goal and drives it to completion through a gated, verifiable pipeline. The architecture separates *thinking* (model-driven planning and research) from *doing* (sandboxed execution with code-based verification) and *committing* (human approval before anything live). Every phase is file-backed and recoverable: plans become directed acyclic graphs (DAGs), runs produce checkpoints, and successful workflows are stored for later recall and adaptation. The agent grows its own capabilities along the way — tools and skills are generated, sandbox-tested, safety-scanned, and adopted only on human approval — but the core goal-execution path stays within a fixed set of flow-critical components.

## Diagram

```mermaid
flowchart TD
    A["system/main.py"] --> B["system/config.py: Config.load"]
    B --> C["system/runtime.py: build governor, memory, sandbox"]
    C --> D["agentic/loop.py: GoalRunner.run"]
    D --> E{"Mode choice"}
    E -->|"Ask mode"| F["agentic/interview.py: InterviewRunner"]
    E -->|"Plan mode (default)"| G["agentic/research.py: Researcher.research"]
    E -->|"Execute mode"| G
    F --> H["agentic/spec.py: Spec.verify"]
    H --> G
    G --> I["agentic/planning.py: PlanningMixin._plan"]
    I --> J["agentic/dag.py: DAG"]
    J --> K{"agentic/verify.py: verify_plan valid?"}
    K -->|"no"| L["agentic/planning.py: _research_and_replan"]
    L --> J
    K -->|"yes"| M["agentic/plan_run.py: PlanRunMixin._execute_plan"]
    M --> N["agentic/dag_executor.py: DAGExecutor.execute"]
    N --> O["capabilities/sandbox.py: Sandbox.run"]
    O --> P["capabilities/tools.py: ToolRegistry.call"]
    P --> Q{"Step succeeded?"}
    Q -->|"no"| R["capabilities/repair.py: repair failed step"]
    R --> S{"attempts < 3?"}
    S -->|"yes"| N
    S -->|"no"| T["plan_run.py: stop/escalate"]
    Q -->|"yes"| U["interface/approval.py: ApprovalGate.ask"]
    U --> V{"Human approved?"}
    V -->|"reject / timeout"| T
    V -->|"approve"| W["Live execution"]
    W --> X{"agentic/verify.py: verified?"}
    X -->|"no"| Y["capabilities/repair.py / rollback"]
    Y --> N
    X -->|"yes"| Z["agentic/run_finalization.py: RunFinalizationMixin"]
    Z --> AA["agentic/dag_store.py: DagStore.learn"]
    AA --> AB["agentic/learn_cycle.py: self-improvement"]
    AB --> AC["Done"]
```

## How it works

The run begins in `system/main.py`, which loads `Config` and lets `system/runtime.py` assemble the governor (budget caps), memory store, and sandbox backend. `GoalRunner.run` in `agentic/loop.py` is the orchestrator. It first branches on mode. In **Ask mode**, `agentic/interview.py`'s `InterviewRunner` interviews the user and produces a `Spec` (`agentic/spec.py`) that `Spec.verify()` gates into a verified spec. In the default **Plan mode** (or straight **Execute mode**), `agentic/research.py`'s `Researcher` gathers facts with sources while `memory/memory.py` recalls relevant past episodes and knowledge.

`agentic/planning.py`'s `PlanningMixin._plan` turns the goal, research context, and skill set into a `DAG` (`agentic/dag.py`) whose nodes carry steps, deliverables, dependencies, and acceptance criteria. `agentic/verify.py`'s `verify_plan` then checks the plan by code; if it fails, `_research_and_replan` loops back to replan.

`agentic/plan_run.py`'s `PlanRunMixin._execute_plan` delegates to `agentic/dag_executor.py`'s `DAGExecutor`, which runs nodes (respecting dependencies, with crash-resume checkpoints) inside `capabilities/sandbox.py`'s `Sandbox`. Sandboxed steps invoke `capabilities/tools.py`'s `ToolRegistry`. Failed steps feed into `capabilities/repair.py`, which retries at most three times before escalating.

Once sandbox execution verifies cleanly, `interface/approval.py`'s `ApprovalGate.ask` presents a single decision card to the human; it **fails closed on timeout**. On approval, live execution runs the approved steps, re-verifies with `verify_plan`, and rolls back on failure. On success, `agentic/run_finalization.py` finalizes the run, `agentic/dag_store.py`'s `DagStore.learn` persists the DAG, and `agentic/learn_cycle.py` runs the idle self-improvement cycle over the skill library so future similar goals reuse and adapt prior workflows.